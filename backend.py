from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import tempfile
from pathlib import Path
import PyPDF2
import faiss
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
# Note: OpenAI integration removed due to dependency conflicts
# from langchain.chains import RetrievalQA
# from langchain_community.llms import OpenAI
# import openai
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv
import uuid
import re
import random

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

class PDFChatbot:
    def __init__(self):
        self.embeddings = None
        self.vectorstore = None
        self.qa_chain = None
        self.fallback_mode = False
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None
        self.text_chunks = []
        self.chunk_metadata = []  # Store metadata for each chunk (page, section, etc.)
        self.document_id = None
        self.filename = None

    def _extract_relevant_sentences(self, question: str, texts: list[str], max_sentences: int = 8) -> str:
        """Select the most relevant sentences from provided texts using TF-IDF similarity to the question."""
        try:
            sentence_delim = re.compile(r"(?<=[\.!?])\s+")
            sentences: list[str] = []
            for t in texts:
                if not t:
                    continue
                parts = sentence_delim.split(t)
                for s in parts:
                    s_clean = s.strip()
                    if len(s_clean) > 20:  # Only meaningful sentences
                        sentences.append(s_clean)
            
            if not sentences:
                return " ".join(texts[:3])  # Fallback
            
            # Use TF-IDF to find most relevant sentences
            if len(sentences) <= max_sentences:
                return " ".join(sentences)
            
            vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
            try:
                tfidf_matrix = vectorizer.fit_transform([question] + sentences)
                question_vector = tfidf_matrix[0:1]
                sentence_vectors = tfidf_matrix[1:]
                
                similarities = cosine_similarity(question_vector, sentence_vectors)[0]
                top_indices = np.argsort(similarities)[-max_sentences:]
                
                return " ".join([sentences[i] for i in sorted(top_indices)])
            except:
                return " ".join(sentences[:max_sentences])
                
        except Exception as e:
            print(f"Error in sentence extraction: {e}")
            return " ".join(texts[:3])

    def _get_fallback_response(self, question: str) -> tuple:
        """Generate a response using TF-IDF similarity when embeddings are not available."""
        if not self.text_chunks or not self.tfidf_vectorizer:
            return "No document has been loaded yet. Please upload a PDF first.", []
        
        try:
            # Transform the question using the same vectorizer
            question_vector = self.tfidf_vectorizer.transform([question])
            
            # Calculate similarities
            similarities = cosine_similarity(question_vector, self.tfidf_matrix)[0]
            
            # Get top 3 most similar chunks
            top_indices = np.argsort(similarities)[-3:][::-1]
            relevant_chunks = [self.text_chunks[i] for i in top_indices if similarities[i] > 0.1]
            
            if not relevant_chunks:
                return "I couldn't find relevant information in the document to answer your question. Please try rephrasing or ask about a different topic.", []
            
            # Get source information for relevant chunks
            sources = self._get_source_context(top_indices[:len(relevant_chunks)])
            
            # Extract relevant sentences from the chunks
            relevant_text = self._extract_relevant_sentences(question, relevant_chunks)
            
            # Generate a simple response
            response = f"Based on the document content, here's what I found:\n\n{relevant_text}\n\n"
            
            if len(relevant_chunks) > 1:
                response += "This information was found across multiple sections of the document."
            
            return response, sources
            
        except Exception as e:
            print(f"Error in fallback response: {e}")
            return "I encountered an error while processing your question. Please try again.", []

    def _get_source_context(self, chunk_indices: list) -> list:
        """Get source context information for given chunk indices."""
        sources = []
        for idx in chunk_indices:
            if idx < len(self.chunk_metadata):
                metadata = self.chunk_metadata[idx]
                source_info = f"Page {metadata.get('page', 'Unknown')}"
                if metadata.get('section'):
                    source_info += f", Section: {metadata['section']}"
                sources.append(source_info)
            else:
                sources.append("Source Unknown")
        return sources

    def _find_chunk_page(self, chunk: str, page_texts: list) -> int:
        """Find which page a chunk likely came from by checking text overlap."""
        chunk_words = set(chunk.lower().split())
        best_page = 1
        max_overlap = 0
        
        for page_num, page_text in page_texts:
            page_words = set(page_text.lower().split())
            overlap = len(chunk_words.intersection(page_words))
            
            if overlap > max_overlap:
                max_overlap = overlap
                best_page = page_num
        
        return best_page

    def process_pdf(self, file_path: str, filename: str) -> bool:
        """Process uploaded PDF file and create searchable index."""
        try:
            # Extract text from PDF with page tracking
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                all_text = ""
                page_texts = []
                
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    page_text = page.extract_text()
                    all_text += page_text + "\n"
                    page_texts.append((page_num, page_text))
            
            if not all_text.strip():
                return False
            
            # Clean and split text
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len
            )
            
            self.text_chunks = text_splitter.split_text(all_text)
            self.chunk_metadata = []
            
            # Create metadata for each chunk with page information
            for chunk in self.text_chunks:
                # Find which page this chunk likely came from
                page_num = self._find_chunk_page(chunk, page_texts)
                metadata = {
                    'page': page_num,
                    'chunk_index': len(self.chunk_metadata),
                    'filename': filename
                }
                self.chunk_metadata.append(metadata)
            
            # Create TF-IDF vectorizer as fallback
            self.tfidf_vectorizer = TfidfVectorizer(
                stop_words='english',
                max_features=1000,
                ngram_range=(1, 2)
            )
            
            self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(self.text_chunks)
            self.fallback_mode = True
            self.document_id = str(uuid.uuid4())
            self.filename = filename
            
            return True
            
        except Exception as e:
            print(f"Error processing PDF: {e}")
            return False

    def ask_question(self, question: str) -> tuple:
        """Ask a question about the loaded document."""
        if not self.text_chunks:
            return "No document has been loaded yet. Please upload a PDF first.", []
        
        if self.fallback_mode:
            return self._get_fallback_response(question)
        
        # If embeddings were available, use them here
        return "Document loaded successfully, but advanced features require additional setup.", []

    def generate_quiz(self, num_questions: int = 5) -> list:
        """Generate multiple choice questions from the document content."""
        if not self.text_chunks:
            return []
        
        quiz_questions = []
        
        # Sample random chunks for question generation
        sample_chunks = random.sample(self.text_chunks, min(num_questions * 2, len(self.text_chunks)))
        
        for i, chunk in enumerate(sample_chunks[:num_questions]):
            try:
                # Split chunk into sentences
                sentences = re.split(r'[.!?]+', chunk)
                sentences = [s.strip() for s in sentences if len(s.strip()) > 30]
                
                if len(sentences) < 2:
                    continue
                
                # Pick the best sentence for question generation
                target_sentence = self._select_best_sentence_for_question(sentences)
                
                # Create question types based on sentence content
                question_data = self._create_question_from_sentence(target_sentence, chunk, sentences)
                
                if question_data:
                    quiz_questions.append(question_data)
                    
            except Exception as e:
                print(f"Error generating question {i}: {e}")
                continue
        
        return quiz_questions
    
    def _select_best_sentence_for_question(self, sentences: list) -> str:
        """Select the best sentence for generating a meaningful question."""
        if not sentences:
            return ""
        
        # Score sentences based on their potential for good questions
        scored_sentences = []
        
        for sentence in sentences:
            score = 0
            
            # Prefer longer sentences (more content)
            if len(sentence) > 60:
                score += 2
            elif len(sentence) > 40:
                score += 1
            
            # Prefer sentences with important words
            words = re.findall(r'\b[A-Za-z]{4,}\b', sentence)
            important_words = [w for w in words if len(w) > 4]
            score += len(important_words)
            
            # Prefer sentences with definition patterns
            if any(pattern in sentence.lower() for pattern in ['is', 'are', 'means', 'refers to', 'defined as']):
                score += 3
            
            # Prefer sentences with factual content
            if any(pattern in sentence.lower() for pattern in ['the', 'a', 'an', 'this', 'that']):
                score += 1
            
            # Avoid sentences that are too short or too long
            if len(sentence) < 30 or len(sentence) > 200:
                score -= 2
            
            scored_sentences.append((score, sentence))
        
        # Sort by score and return the best one
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        return scored_sentences[0][1] if scored_sentences else sentences[0]
    
    def _create_question_from_sentence(self, sentence: str, full_chunk: str, all_sentences: list) -> dict:
        """Create a meaningful question from a sentence using improved heuristics."""
        try:
            # Clean and prepare the sentence
            sentence = sentence.strip()
            if len(sentence) < 30:
                return None
            
            # Find important nouns, adjectives, and key terms
            words = re.findall(r'\b[A-Za-z]{4,}\b', sentence)
            stop_words = {
                'this', 'that', 'with', 'have', 'will', 'from', 'they', 'been', 'were', 'said', 
                'each', 'which', 'their', 'time', 'would', 'there', 'could', 'other', 'more', 
                'very', 'what', 'know', 'just', 'into', 'your', 'work', 'first', 'well', 'year', 
                'good', 'much', 'some', 'time', 'very', 'when', 'come', 'here', 'make', 'like', 
                'long', 'make', 'many', 'over', 'such', 'take', 'than', 'them', 'these', 'through'
            }
            
            important_words = [w for w in words if w.lower() not in stop_words and len(w) > 3]
            
            if len(important_words) < 2:
                return None
            
            # Create different types of meaningful questions
            question_types = self._generate_question_types(sentence, important_words, all_sentences)
            
            if not question_types:
                return None
            
            selected_type = random.choice(question_types)
            
            # Generate better options
            options = self._generate_improved_options(selected_type, important_words, all_sentences)
            
            if len(options) < 3:
                return None
            
            return {
                'id': str(uuid.uuid4()),
                'question': selected_type['question'],
                'options': options,
                'correct_answer': selected_type['answer'],
                'explanation': selected_type['explanation'],
                'type': selected_type['type']
            }
            
        except Exception as e:
            print(f"Error creating question: {e}")
            return None
    
    def _generate_question_types(self, sentence: str, important_words: list, all_sentences: list) -> list:
        """Generate different types of meaningful questions."""
        questions = []
        
        # Type 1: Fill in the blank with important concept
        if len(important_words) >= 2:
            key_word = random.choice(important_words)
            blank_sentence = sentence.replace(key_word, '_____')
            if '_____' in blank_sentence:
                questions.append({
                    'type': 'fill_blank',
                    'question': f'Complete the following sentence: "{blank_sentence}"',
                    'answer': key_word,
                    'explanation': f'This question tests understanding of the key concept: {key_word}',
                    'context': sentence
                })
        
        # Type 2: What/Who/When questions
        if any(word in sentence.lower() for word in ['is', 'are', 'was', 'were', 'will be']):
            key_word = random.choice(important_words)
            if 'is' in sentence.lower() or 'are' in sentence.lower():
                questions.append({
                    'type': 'what_is',
                    'question': f'According to the document, what is "{key_word}"?',
                    'answer': key_word,
                    'explanation': f'The document explains {key_word} in this context: {sentence[:80]}...',
                    'context': sentence
                })
        
        # Type 3: Definition or explanation questions
        if len(important_words) >= 2:
            key_word = random.choice(important_words)
            questions.append({
                'type': 'definition',
                'question': f'What does "{key_word}" refer to in this context?',
                'answer': key_word,
                'explanation': f'"{key_word}" is explained in the document as shown in this passage.',
                'context': sentence
            })
        
        # Type 4: True/False style questions
        if len(sentence) > 50:
            key_word = random.choice(important_words)
            questions.append({
                'type': 'true_false',
                'question': f'True or False: "{key_word}" is mentioned as an important concept in this document.',
                'answer': 'True',
                'explanation': f'The document discusses {key_word} as shown in this passage.',
                'context': sentence
            })
        
        # Type 5: Multiple choice about the main topic
        if len(important_words) >= 3:
            key_word = random.choice(important_words)
            questions.append({
                'type': 'main_topic',
                'question': f'Which of the following is a key concept discussed in this section?',
                'answer': key_word,
                'explanation': f'"{key_word}" is identified as a key concept based on the document content.',
                'context': sentence
            })
        
        # Type 6: Better fill-in-the-blank with context
        if len(important_words) >= 2 and len(sentence) > 60:
            key_word = random.choice(important_words)
            # Create a more natural blank by finding the word in context
            words_in_sentence = sentence.split()
            if key_word in words_in_sentence:
                # Create a more natural blank
                modified_sentence = sentence.replace(key_word, '_____')
                questions.append({
                    'type': 'context_blank',
                    'question': f'Fill in the blank: "{modified_sentence}"',
                    'answer': key_word,
                    'explanation': f'This tests understanding of "{key_word}" in the given context.',
                    'context': sentence
                })
        
        # Type 7: Comprehension questions
        if len(sentence) > 80:
            key_word = random.choice(important_words)
            questions.append({
                'type': 'comprehension',
                'question': f'Based on the document, what is the primary focus regarding "{key_word}"?',
                'answer': key_word,
                'explanation': f'The document discusses "{key_word}" as shown in this passage.',
                'context': sentence
            })
        
        # Type 8: Better definition questions
        if len(important_words) >= 2:
            key_word = random.choice(important_words)
            questions.append({
                'type': 'better_definition',
                'question': f'In the context of this document, "{key_word}" refers to:',
                'answer': key_word,
                'explanation': f'The document provides context for understanding "{key_word}".',
                'context': sentence
            })
        
        return questions
    
    def _generate_improved_options(self, question_data: dict, important_words: list, all_sentences: list) -> list:
        """Generate meaningful multiple choice options."""
        correct_answer = question_data['answer']
        question_type = question_data['type']
        options = [correct_answer]
        
        # Generate contextually relevant distractors
        if question_type == 'fill_blank':
            # For fill-in-the-blank, use other important words from the context
            other_words = [w for w in important_words if w != correct_answer]
            if len(other_words) >= 3:
                options.extend(random.sample(other_words, 3))
            else:
                # Add generic but relevant distractors
                generic_options = ['process', 'method', 'approach', 'system', 'technique']
                options.extend(random.sample(generic_options, 3))
        
        elif question_type == 'what_is':
            # For "what is" questions, use other concepts from the document
            other_words = [w for w in important_words if w != correct_answer]
            generic_options = ['a process', 'a method', 'a concept', 'a tool', 'a technique', 'a system']
            all_distractors = other_words + generic_options
            options.extend(random.sample(all_distractors, 3))
        
        elif question_type == 'definition':
            # For definition questions, use related terms
            other_words = [w for w in important_words if w != correct_answer]
            generic_options = ['a process', 'a method', 'a concept', 'a tool', 'a technique']
            all_distractors = other_words + generic_options
            options.extend(random.sample(all_distractors, 3))
        
        elif question_type == 'true_false':
            # For true/false questions, provide clear options
            return ['True', 'False']
        
        elif question_type == 'main_topic':
            # For main topic questions, use other important words
            other_words = [w for w in important_words if w != correct_answer]
            if len(other_words) >= 3:
                options.extend(random.sample(other_words, 3))
            else:
                generic_options = ['process', 'method', 'approach', 'system', 'technique', 'concept']
                options.extend(random.sample(generic_options, 3))
        
        elif question_type == 'context_blank':
            # For context blanks, use other words from the same context
            other_words = [w for w in important_words if w != correct_answer]
            if len(other_words) >= 3:
                options.extend(random.sample(other_words, 3))
            else:
                generic_options = ['approach', 'method', 'process', 'system', 'technique', 'concept']
                options.extend(random.sample(generic_options, 3))
        
        elif question_type == 'comprehension':
            # For comprehension questions, use related concepts
            other_words = [w for w in important_words if w != correct_answer]
            generic_options = ['process', 'method', 'approach', 'system', 'technique', 'concept', 'tool']
            all_distractors = other_words + generic_options
            options.extend(random.sample(all_distractors, 3))
        
        elif question_type == 'better_definition':
            # For better definition questions, use related terms
            other_words = [w for w in important_words if w != correct_answer]
            generic_options = ['a process', 'a method', 'a concept', 'a tool', 'a technique', 'a system']
            all_distractors = other_words + generic_options
            options.extend(random.sample(all_distractors, 3))
        
        # Remove duplicates and shuffle
        options = list(set(options))
        random.shuffle(options)
        
        # Ensure we have exactly 4 options
        while len(options) < 4:
            generic_fillers = ['approach', 'method', 'process', 'system', 'concept', 'technique', 'tool', 'strategy']
            filler = random.choice(generic_fillers)
            if filler not in options:
                options.append(filler)
        
        return options[:4]

    def clear_document(self):
        """Clear the current document and reset state."""
        self.embeddings = None
        self.vectorstore = None
        self.qa_chain = None
        self.fallback_mode = False
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None
        self.text_chunks = []
        self.chunk_metadata = []
        self.document_id = None
        self.filename = None

# Global chatbot instance
chatbot = PDFChatbot()

@app.route('/api/status', methods=['GET'])
def get_status():
    """Check if a document is currently loaded."""
    return jsonify({
        'document_loaded': len(chatbot.text_chunks) > 0,
        'chunks_count': len(chatbot.text_chunks),
        'document_id': chatbot.document_id,
        'filename': chatbot.filename
    })

@app.route('/api/upload', methods=['POST'])
def upload_pdf():
    """Upload and process a PDF file."""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'success': False, 'error': 'Please upload a PDF file'}), 400
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            file.save(tmp_file.name)
            temp_path = tmp_file.name
        
        try:
            # Process the PDF
            if chatbot.process_pdf(temp_path, file.filename):
                return jsonify({
                    'success': True,
                    'message': 'PDF processed successfully',
                    'document_id': chatbot.document_id,
                    'chunks_count': len(chatbot.text_chunks),
                    'filename': chatbot.filename
                })
            else:
                return jsonify({'success': False, 'error': 'Failed to process PDF. The file might be corrupted or contain no extractable text.'}), 400
                
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
                
    except Exception as e:
        return jsonify({'success': False, 'error': f'Upload failed: {str(e)}'}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    """Send a question about the uploaded document."""
    try:
        data = request.get_json()
        if not data or 'question' not in data:
            return jsonify({'success': False, 'error': 'No question provided'}), 400
        
        question = data['question'].strip()
        if not question:
            return jsonify({'success': False, 'error': 'Question cannot be empty'}), 400
        
        answer, sources = chatbot.ask_question(question)
        
        return jsonify({
            'success': True,
            'answer': answer,
            'sources': sources,
            'question': question
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Chat failed: {str(e)}'}), 500

@app.route('/api/quiz', methods=['POST'])
def generate_quiz():
    """Generate quiz questions from the uploaded document."""
    try:
        data = request.get_json() or {}
        num_questions = data.get('num_questions', 5)
        
        # Validate number of questions
        if not isinstance(num_questions, int) or num_questions < 1 or num_questions > 10:
            num_questions = 5
        
        if not chatbot.text_chunks:
            return jsonify({
                'success': False, 
                'error': 'No document loaded. Please upload a PDF first.'
            }), 400
        
        quiz_questions = chatbot.generate_quiz(num_questions)
        
        if not quiz_questions:
            return jsonify({
                'success': False,
                'error': 'Could not generate quiz questions from the document. The document might be too short or lack suitable content.'
            }), 400
        
        return jsonify({
            'success': True,
            'quiz': {
                'questions': quiz_questions,
                'total_questions': len(quiz_questions),
                'document_id': chatbot.document_id,
                'filename': chatbot.filename
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Quiz generation failed: {str(e)}'}), 500

@app.route('/api/clear', methods=['POST'])
def clear_document():
    """Clear the currently loaded document."""
    try:
        chatbot.clear_document()
        return jsonify({
            'success': True,
            'message': 'Document cleared successfully'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': f'Clear failed: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
