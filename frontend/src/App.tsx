import { useEffect, useState } from "react";
import "./App.css";

type DocumentItem = {
  id: number;
  filename: string;
};

type Source = {
  document_id: number;
  filename: string;
  chunk_text: string;
  similarity_score: number;
  rerank_score: number;
};

type AskResponse = {
  answer: string;
  sources: Source[];
};

function App() {
  const [file, setFile] = useState<File | null>(null);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);

  const [question, setQuestion] = useState("");

  const [answer, setAnswer] = useState<AskResponse | null>(null);

  const [message, setMessage] = useState("");

  const [uploadLoading, setUploadLoading] = useState(false);

  const [askLoading, setAskLoading] = useState(false);

  const fetchDocuments = async () => {
    const response = await fetch("http://localhost:8000/documents");

    const data = await response.json();

    setDocuments(data);
  };

  useEffect(() => {
    const loadDocuments = async () => {
      await fetchDocuments();
    };

    loadDocuments();
  }, []);

  const uploadDocument = async () => {
    if (!file) {
      setMessage("Select a file first.");
      return;
    }

    setUploadLoading(true);

    const formData = new FormData();

    formData.append("file", file);

    try {
      const response = await fetch("http://localhost:8000/documents/upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Upload failed");
      }

      setMessage("Document uploaded successfully.");

      fetchDocuments();
    } catch {
      setMessage("Upload failed.");
    } finally {
      setUploadLoading(false);
    }
  };

  const [selectedDocumentId, setSelectedDocumentId] = useState<number | null>(null);

  <select
  value={selectedDocumentId || ""}
  onChange={(e) =>
    setSelectedDocumentId(Number(e.target.value))
  }
>
  <option value="">
    Select Document
  </option>

  {
    documents.map((doc) => (
      <option
        key={doc.id}
        value={doc.id}
      >
        {doc.filename}
      </option>
    ))
  }
</select>

  const askQuestion = async () => {
    if (!question.trim()) {
      setMessage("Enter a question.");
      return;
    }

    setAskLoading(true);

    const formData = new FormData();

    formData.append("question", question);

    try {
      const response = await fetch("http://localhost:8000/ask", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      setAnswer(data);
    } catch {
      setMessage("Question failed.");
    } finally {
      setAskLoading(false);
    }
  };

  return (
    <div className="page">
      <div className="container">
        <h1>AI Enterprise Knowledge Assistant</h1>

        <div className="card">
          <h2>Upload Document</h2>

          <input
            type="file"
            accept=".pdf,.txt"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />

          <button onClick={uploadDocument} disabled={uploadLoading}>
            {uploadLoading ? "Uploading..." : "Upload"}
          </button>
        </div>

        <div className="card">
          <h2>Uploaded Documents</h2>

          <ul>
            {documents.map((doc) => (
              <li key={doc.id}>{doc.filename}</li>
            ))}
          </ul>
        </div>

        <div className="card">
          <h2>Ask Question</h2>

          <textarea
            placeholder="Ask question..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />

          <button onClick={askQuestion} disabled={askLoading}>
            {askLoading ? "Thinking..." : "Ask"}
          </button>
        </div>

        {message && <div className="message">{message}</div>}

        {answer && (
          <div className="result">
            <h2>Answer</h2>

            <p className="answer">{answer.answer}</p>

           <details className="sources-section">

  <summary>
    View Sources & Retrieval Details
  </summary>

  {
    answer.sources.map((source, index) => (

      <div
        className="source"
        key={index}
      >

        <h3>
          Rank #{index + 1}
          {" - "}
          {source.filename}
        </h3>

        <p>
          <strong>Vector Similarity:</strong>
          {" "}
          {source.similarity_score}
        </p>

        <p>
          <strong>Re-rank Score:</strong>
          {" "}
          {source.rerank_score}
        </p>
        
        <p>{source.chunk_text}</p>

      </div>
    ))
  }

</details>
          </div>
        )}
      </div>
    </div>
  );


  
}

export default App;
