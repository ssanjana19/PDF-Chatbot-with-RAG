# PDF Chatbot with RAG

A minimal chatbot that allows users to upload PDF documents and ask natural language questions about their contents using Retrieval-Augmented Generation (RAG) technology.

## Features

- 📄 **PDF Upload**: Upload and process PDF documents
- 🤖 **Smart Q&A**: Ask natural language questions about document content
- 🔍 **RAG Technology**: Uses Retrieval-Augmented Generation for accurate answers
- ⚡ **Fast Processing**: Quick text extraction and response generation
- 🎨 **Modern UI**: Beautiful React frontend with responsive design
- 🔧 **RESTful API**: Clean Flask backend with proper error handling
- 🎯 **Interactive Quiz Mode**: Generate multiple choice questions from document content
- 📍 **Source Context**: See exactly which pages provided each answer (explainability)
- 🎓 **Educational Features**: Perfect for learning, testing, and evaluation

## Technology Stack

### Backend
- **Flask**: Web framework for API endpoints
- **PyPDF2**: PDF text extraction
- **LangChain**: Text chunking and processing
- **scikit-learn**: TF-IDF vectorization for similarity search
- **Flask-CORS**: Cross-origin resource sharing

### Frontend
- **React**: Modern UI framework
- **Lucide React**: Beautiful icons
- **Axios**: HTTP client for API calls
- **CSS3**: Modern styling with gradients and animations

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Node.js 16 or higher
- npm or yarn

### Backend Setup

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the Flask backend**:
   ```bash
   python backend.py
   ```
   
   The backend will run on `http://localhost:5000`

### Frontend Setup

1. **Install Node.js dependencies**:
   ```bash
   npm install
   ```

2. **Start the React development server**:
   ```bash
   npm start
   ```
   
   The frontend will run on `http://localhost:3000`

## Usage

1. **Upload a PDF**: 
   - Open the application in your browser
   - Click "Choose PDF File" and select a PDF document
   - Wait for the document to be processed

2. **Ask Questions**:
   - Once uploaded, you'll be redirected to the chat interface
   - Type your questions about the document content
   - Get intelligent answers with source page references

3. **Generate Quiz**:
   - Click the "Generate Quiz" button in the chat header
   - Answer multiple choice questions based on the document
   - View your score and detailed question review

4. **View Source Context**:
   - Each answer shows which pages provided the information
   - Click on source references to verify information
   - Full transparency and explainability

5. **Example Questions**:
   - "What is this document about?"
   - "What are the main findings?"
   - "Who are the authors?"
   - "What methodology was used?"
   - "List all the types mentioned"

## API Endpoints

### `POST /api/upload`
Upload and process a PDF file.

**Request**: Multipart form data with `file` field
**Response**: 
```json
{
  "success": true,
  "message": "PDF processed successfully",
  "document_id": "uuid",
  "chunks_count": 25,
  "filename": "document.pdf"
}
```

### `POST /api/chat`
Send a question about the uploaded document.

**Request**:
```json
{
  "question": "What is this document about?"
}
```

**Response**:
```json
{
  "success": true,
  "answer": "Based on the document content...",
  "sources": ["Page 3", "Page 5", "Page 7"],
  "question": "What is this document about?"
}
```

### `GET /api/status`
Check if a document is currently loaded.

**Response**:
```json
{
  "document_loaded": true,
  "chunks_count": 25,
  "document_id": "uuid"
}
```

### `POST /api/quiz`
Generate interactive quiz questions from the uploaded document.

**Request**:
```json
{
  "num_questions": 5
}
```

**Response**:
```json
{
  "success": true,
  "quiz": {
    "questions": [
      {
        "id": "uuid",
        "question": "Complete the following sentence: 'The _____ process involves...'",
        "options": ["machine learning", "data processing", "analysis", "method"],
        "correct_answer": "machine learning",
        "explanation": "This tests understanding of the key concept: machine learning",
        "type": "fill_blank"
      }
    ],
    "total_questions": 5,
    "document_id": "uuid",
    "filename": "document.pdf"
  }
}
```

### `POST /api/clear`
Clear the currently loaded document.

**Response**:
```json
{
  "success": true,
  "message": "Document cleared"
}
```

## How It Works

1. **PDF Processing**: 
   - Uploaded PDFs are processed using PyPDF2
   - Text is extracted and cleaned with page number tracking
   - Content is split into manageable chunks with metadata

2. **Vectorization**:
   - Text chunks are vectorized using TF-IDF
   - This creates a searchable index of the document content
   - Each chunk is mapped to its source page for reference

3. **Question Answering**:
   - User questions are processed and vectorized
   - Similarity search finds relevant document chunks
   - Most relevant content is returned with source page references

4. **Quiz Generation**:
   - Intelligent sentence selection for meaningful questions
   - Multiple question types: fill-in-the-blank, definitions, comprehension
   - Context-aware multiple choice options
   - Smart scoring and detailed explanations

5. **Source Context (Explainability)**:
   - Page numbers tracked during PDF processing
   - Source attribution for every answer
   - Full transparency and verifiability

6. **RAG Implementation**:
   - Retrieval: Find relevant document sections
   - Augmentation: Use found content as context
   - Generation: Provide comprehensive answers with sources

## Quiz Features

### Question Types
- **Fill-in-the-Blank**: Complete sentences with key terms
- **Definition Questions**: Understand key concepts and terms
- **Comprehension**: Test understanding of document content
- **True/False**: Verify factual statements
- **Multiple Choice**: Choose from contextually relevant options

### Smart Generation
- **Intelligent Sentence Selection**: Picks the best content for questions
- **Context-Aware Options**: Distractors based on document content
- **Progressive Difficulty**: Questions adapt to content complexity
- **Detailed Explanations**: Learn from both correct and incorrect answers

## Source Context Features

### Explainability
- **Page References**: See exactly which pages provided each answer
- **Source Attribution**: Full transparency for every response
- **Verification**: Users can check original document content
- **Trust Building**: Know where every piece of information comes from

### Technical Implementation
- **Page Tracking**: Each chunk mapped to source page during processing
- **Metadata Storage**: Comprehensive tracking of document structure
- **Smart Mapping**: Text overlap analysis for accurate page attribution
- **Visual Display**: Clean, professional source reference cards

## File Structure

```
pdf-chatbot/
├── backend.py              # Flask API server with quiz & source features
├── app.py                  # Original Streamlit app (kept for reference)
├── requirements.txt        # Python dependencies
├── package.json           # Node.js dependencies
├── start.bat              # Windows script to start both servers
├── stop.bat               # Windows script to stop all servers
├── restart.bat            # Windows script to restart servers
├── public/
│   └── index.html         # HTML template
└── src/
    ├── index.js           # React entry point
    ├── index.css          # Global styles
    ├── App.js             # Main React component with quiz UI
    └── App.css            # Component styles including quiz & source styles
```

## Development

### Quick Start (Recommended)

**Windows:**
```bash
# Start both servers
.\start.bat

# Stop all servers
.\stop.bat

# Restart servers
.\restart.bat
```

### Manual Development Mode

1. **Backend** (Terminal 1):
   ```bash
   python backend.py
   ```

2. **Frontend** (Terminal 2):
   ```bash
   npm start
   ```

### Server Management

- **Backend URL**: http://localhost:5000
- **Frontend URL**: http://localhost:3000
- **API Status**: http://localhost:5000/api/status

### Building for Production

1. **Build React app**:
   ```bash
   npm run build
   ```

2. **Serve with Flask** (modify backend.py to serve static files):
   ```python
   from flask import send_from_directory
   
   @app.route('/', defaults={'path': ''})
   @app.route('/<path:path>')
   def serve(path):
       if path != "" and os.path.exists(os.path.join('build', path)):
           return send_from_directory('build', path)
       else:
           return send_from_directory('build', 'index.html')
   ```

## Troubleshooting

### Common Issues

1. **PDF not processing**:
   - Ensure the PDF contains extractable text (not just images)
   - Try with a different PDF file
   - Check the console for error messages

2. **CORS errors**:
   - Make sure Flask-CORS is installed
   - Verify the backend is running on port 5000

3. **Module not found errors**:
   - Run `pip install -r requirements.txt` again
   - Check Python version compatibility

4. **Frontend not connecting to backend**:
   - Verify both servers are running
   - Check that the proxy is set in package.json

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Recent Features Added

- [x] **Interactive Quiz Mode**: Generate MCQs from document content
- [x] **Source Context**: Show page numbers for each answer (explainability)
- [x] **Improved Question Generation**: Better fill-in-the-blank and comprehension questions
- [x] **Enhanced UI**: Modern quiz interface with progress tracking
- [x] **Server Management Scripts**: Easy start/stop/restart commands
- [x] **Responsive Design**: Mobile-friendly quiz and source displays

## Future Enhancements

- [ ] Support for multiple document formats (DOCX, TXT)
- [ ] Document persistence and user accounts
- [ ] Advanced RAG with vector databases
- [ ] Chat history and conversation management
- [ ] Export chat conversations and quiz results
- [ ] Batch document processing
- [ ] Advanced search and filtering
- [ ] Multiple quiz difficulty levels
- [ ] Quiz statistics and analytics
- [ ] Collaborative quiz sharing


