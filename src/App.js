import React, { useState, useEffect, useRef } from 'react';
import { Upload, MessageCircle, FileText, Send, Trash2, ArrowLeft, HelpCircle, CheckCircle, XCircle, RotateCcw } from 'lucide-react';
import './App.css';

function App() {
  const [currentView, setCurrentView] = useState('upload');
  const [documentLoaded, setDocumentLoaded] = useState(false);
  const [documentName, setDocumentName] = useState('');
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const messagesEndRef = useRef(null);
  
  // Quiz-related state
  const [quiz, setQuiz] = useState(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [showResults, setShowResults] = useState(false);
  const [quizScore, setQuizScore] = useState(0);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);

  // Check if document is loaded on component mount
  useEffect(() => {
    checkDocumentStatus();
  }, []);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const checkDocumentStatus = async () => {
    try {
      const response = await fetch('/api/status');
      const data = await response.json();
      if (data.document_loaded) {
        setDocumentLoaded(true);
        setCurrentView('chat');
      }
    } catch (error) {
      console.error('Error checking document status:', error);
    }
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF file');
      return;
    }

    setIsLoading(true);
    setError('');
    setSuccess('');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (data.success) {
        setDocumentLoaded(true);
        setDocumentName(data.filename);
        setSuccess(`PDF processed successfully! Extracted ${data.chunks_count} text chunks.`);
        setCurrentView('chat');
        setMessages([]);
      } else {
        setError(data.error || 'Failed to process PDF');
      }
    } catch (error) {
      setError('Error uploading file. Please try again.');
      console.error('Upload error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = inputMessage.trim();
    setInputMessage('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question: userMessage }),
      });

      const data = await response.json();

      if (data.success) {
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: data.answer,
          sources: data.sources || []
        }]);
      } else {
        setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${data.error}` }]);
      }
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Error: Failed to get response. Please try again.' }]);
      console.error('Chat error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const clearDocument = async () => {
    try {
      await fetch('/api/clear', { method: 'POST' });
      setDocumentLoaded(false);
      setDocumentName('');
      setMessages([]);
      setCurrentView('upload');
      setSuccess('Document cleared successfully');
    } catch (error) {
      setError('Error clearing document');
      console.error('Clear error:', error);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const goBackToUpload = () => {
    setCurrentView('upload');
  };

  const generateQuiz = async () => {
    setIsGeneratingQuiz(true);
    setError('');
    
    try {
      const response = await fetch('/api/quiz', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ num_questions: 5 }),
      });

      const data = await response.json();

      if (data.success) {
        setQuiz(data.quiz);
        setCurrentQuestionIndex(0);
        setSelectedAnswers({});
        setShowResults(false);
        setQuizScore(0);
        setCurrentView('quiz');
      } else {
        setError(data.error || 'Failed to generate quiz');
      }
    } catch (error) {
      setError('Error generating quiz. Please try again.');
      console.error('Quiz generation error:', error);
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  const handleAnswerSelect = (questionId, answer) => {
    setSelectedAnswers(prev => ({
      ...prev,
      [questionId]: answer
    }));
  };

  const nextQuestion = () => {
    if (currentQuestionIndex < quiz.questions.length - 1) {
      setCurrentQuestionIndex(currentQuestionIndex + 1);
    } else {
      finishQuiz();
    }
  };

  const previousQuestion = () => {
    if (currentQuestionIndex > 0) {
      setCurrentQuestionIndex(currentQuestionIndex - 1);
    }
  };

  const finishQuiz = () => {
    let score = 0;
    quiz.questions.forEach(question => {
      if (selectedAnswers[question.id] === question.correct_answer) {
        score++;
      }
    });
    setQuizScore(score);
    setShowResults(true);
  };

  const resetQuiz = () => {
    setQuiz(null);
    setCurrentQuestionIndex(0);
    setSelectedAnswers({});
    setShowResults(false);
    setQuizScore(0);
  };

  const goBackToChat = () => {
    setCurrentView('chat');
    resetQuiz();
  };

  if (currentView === 'upload') {
    return (
      <div className="app">
        <div className="container">
          <div className="header">
            <h1>
              <FileText className="icon" />
              PDF Chatbot with RAG
            </h1>
            <p>Upload your PDF document and start asking questions about its content</p>
          </div>

          <div className="upload-section">
            <div className="card upload-card">
              <div className="upload-area">
                <Upload className="upload-icon" />
                <h3>Upload Your PDF Document</h3>
                <p>Choose a PDF file to start chatting about its content</p>
                
                <div className="file-input-wrapper">
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={handleFileUpload}
                    className="file-input"
                    id="pdf-upload"
                    disabled={isLoading}
                  />
                  <label htmlFor="pdf-upload" className="file-input-label">
                    {isLoading ? (
                      <>
                        <div className="loading"></div>
                        Processing PDF...
                      </>
                    ) : (
                      <>
                        <Upload className="icon" />
                        Choose PDF File
                      </>
                    )}
                  </label>
                </div>
              </div>
            </div>

            {error && <div className="error">{error}</div>}
            {success && <div className="success">{success}</div>}

            <div className="features">
              <h3>Features</h3>
              <div className="feature-grid">
                <div className="feature-item">
                  <FileText className="feature-icon" />
                  <h4>PDF Text Extraction</h4>
                  <p>Extract and process text from any PDF document</p>
                </div>
                <div className="feature-item">
                  <MessageCircle className="feature-icon" />
                  <h4>Smart Q&A</h4>
                  <p>Ask natural language questions about document content</p>
                </div>
                <div className="feature-item">
                  <Send className="feature-icon" />
                  <h4>RAG Technology</h4>
                  <p>Retrieval-Augmented Generation for accurate answers</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (currentView === 'quiz') {
    return (
      <div className="app">
        <div className="container">
          <div className="quiz-header">
            <div className="header-left">
              <button onClick={goBackToChat} className="btn btn-secondary">
                <ArrowLeft className="icon" />
                Back to Chat
              </button>
              <div className="document-info">
                <h1>
                  <HelpCircle className="icon" />
                  Quiz Mode
                </h1>
                <p>Document: {documentName}</p>
              </div>
            </div>
          </div>

          {error && <div className="error">{error}</div>}

          {quiz && !showResults && (
            <div className="quiz-container">
              <div className="quiz-progress">
                <div className="progress-bar">
                  <div 
                    className="progress-fill" 
                    style={{ width: `${((currentQuestionIndex + 1) / quiz.questions.length) * 100}%` }}
                  ></div>
                </div>
                <p>Question {currentQuestionIndex + 1} of {quiz.questions.length}</p>
              </div>

              <div className="quiz-question">
                <div className="question-card">
                  <h3>{quiz.questions[currentQuestionIndex].question}</h3>
                  <div className="options">
                    {quiz.questions[currentQuestionIndex].options.map((option, index) => (
                      <button
                        key={index}
                        className={`option-btn ${
                          selectedAnswers[quiz.questions[currentQuestionIndex].id] === option ? 'selected' : ''
                        }`}
                        onClick={() => handleAnswerSelect(quiz.questions[currentQuestionIndex].id, option)}
                      >
                        <span className="option-letter">{String.fromCharCode(65 + index)}</span>
                        {option}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="quiz-navigation">
                  <button 
                    onClick={previousQuestion}
                    disabled={currentQuestionIndex === 0}
                    className="btn btn-secondary"
                  >
                    Previous
                  </button>
                  <button 
                    onClick={nextQuestion}
                    className="btn btn-primary"
                  >
                    {currentQuestionIndex === quiz.questions.length - 1 ? 'Finish Quiz' : 'Next Question'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {quiz && showResults && (
            <div className="quiz-results">
              <div className="results-card">
                <div className="score-display">
                  <h2>Quiz Complete! 🎉</h2>
                  <div className="score-circle">
                    <span className="score-number">{quizScore}</span>
                    <span className="score-total">/ {quiz.questions.length}</span>
                  </div>
                  <p className="score-percentage">
                    {Math.round((quizScore / quiz.questions.length) * 100)}% Correct
                  </p>
                </div>

                <div className="results-breakdown">
                  <h3>Question Review</h3>
                  {quiz.questions.map((question, index) => {
                    const isCorrect = selectedAnswers[question.id] === question.correct_answer;
                    return (
                      <div key={question.id} className={`result-item ${isCorrect ? 'correct' : 'incorrect'}`}>
                        <div className="result-icon">
                          {isCorrect ? <CheckCircle className="icon" /> : <XCircle className="icon" />}
                        </div>
                        <div className="result-content">
                          <h4>Question {index + 1}</h4>
                          <p>{question.question}</p>
                          <div className="result-answers">
                            <p><strong>Your answer:</strong> {selectedAnswers[question.id] || 'Not answered'}</p>
                            <p><strong>Correct answer:</strong> {question.correct_answer}</p>
                          </div>
                          <p className="explanation">{question.explanation}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="results-actions">
                  <button onClick={generateQuiz} className="btn btn-primary">
                    <RotateCcw className="icon" />
                    Try Another Quiz
                  </button>
                  <button onClick={goBackToChat} className="btn btn-secondary">
                    Back to Chat
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <div className="container">
        <div className="chat-header">
          <div className="header-left">
            <button onClick={goBackToUpload} className="btn btn-secondary">
              <ArrowLeft className="icon" />
              Back to Upload
            </button>
            <div className="document-info">
              <h1>
                <MessageCircle className="icon" />
                Chat with Your PDF
              </h1>
              <p>Document: {documentName}</p>
            </div>
          </div>
          <div className="header-right">
            <button 
              onClick={generateQuiz} 
              className="btn btn-primary"
              disabled={isGeneratingQuiz}
            >
              {isGeneratingQuiz ? (
                <>
                  <div className="loading"></div>
                  Generating...
                </>
              ) : (
                <>
                  <HelpCircle className="icon" />
                  Generate Quiz
                </>
              )}
            </button>
            <button onClick={clearDocument} className="btn btn-secondary">
              <Trash2 className="icon" />
              Clear Document
            </button>
          </div>
        </div>

        <div className="chat-container">
          <div className="messages">
            {messages.length === 0 ? (
              <div className="welcome-message">
                <MessageCircle className="welcome-icon" />
                <h3>Welcome to the Chat!</h3>
                <p>Ask me anything about your uploaded document.</p>
                <div className="example-questions">
                  <h4>Try asking:</h4>
                  <ul>
                    <li>What is this document about?</li>
                    <li>What are the main findings?</li>
                    <li>Who are the authors?</li>
                    <li>What methodology was used?</li>
                    <li>List all the types mentioned</li>
                  </ul>
                </div>
              </div>
            ) : (
              messages.map((message, index) => (
                <div key={index} className={`message ${message.role} fade-in`}>
                  <div className="message-content">
                    {message.content}
                  </div>
                  {message.sources && message.sources.length > 0 && (
                    <div className="message-sources">
                      <div className="sources-header">
                        <FileText className="icon" />
                        <span>Sources:</span>
                      </div>
                      <div className="sources-list">
                        {message.sources.map((source, sourceIndex) => (
                          <span key={sourceIndex} className="source-item">
                            {source}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
            {isLoading && (
              <div className="message assistant fade-in">
                <div className="message-content">
                  <div className="loading"></div>
                  Thinking...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="input-area">
            <div className="input-wrapper">
              <textarea
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask a question about the PDF..."
                className="message-input"
                rows="1"
                disabled={isLoading}
              />
              <button
                onClick={handleSendMessage}
                disabled={!inputMessage.trim() || isLoading}
                className="send-button"
              >
                <Send className="icon" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
