
import { useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [file, setFile] = useState(null);
  const [invoice, setInvoice] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragActive, setDragActive] = useState(false);

  function handleFileChange(selectedFile) {
    setError("");
    setInvoice(null);

    if (!selectedFile) return;

    if (selectedFile.type !== "application/pdf") {
      setFile(null);
      setError("Please select a PDF file.");
      return;
    }

    setFile(selectedFile);
  }

  async function handleUpload(event) {
    event.preventDefault();

    if (!file) {
      setError("Please select an invoice PDF first.");
      return;
    }

    setLoading(true);
    setError("");
    setInvoice(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/api/invoices/upload`, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Invoice upload failed.");
      }

      setInvoice(result);
    } catch (err) {
      setError(
        err.message ||
          "Could not connect to the backend. Please check that the server is running."
      );
    } finally {
      setLoading(false);
    }
  }

  function formatCurrency(value) {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      minimumFractionDigits: 2,
    }).format(Number(value || 0));
  }

  const data = invoice?.extracted_data;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">GST</div>
          <div>
            <h2>Invoice Inbox</h2>
            <span>CA Firm Workspace</span>
          </div>
        </div>

        <nav className="navigation">
          <p className="nav-heading">WORKSPACE</p>
          <a href="#dashboard" className="nav-link active">
            <span>▦</span> Dashboard
          </a>
          <a href="#upload" className="nav-link">
            <span>⇧</span> Upload Invoices
          </a>
          <a href="#results" className="nav-link">
            <span>▤</span> Extracted Details
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="security-note">
            <span>🔒</span>
            <strong>Secure workspace</strong>
            <p>Invoice processing workspace for accounting teams.</p>
          </div>
          <p className="version">GST Invoice Inbox · v1.0.0</p>
        </div>
      </aside>

      <main className="main-content" id="dashboard">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / Dashboard</p>
            <h1>GST Invoice Dashboard</h1>
          </div>
          <div className="profile">
            <div className="profile-avatar">CA</div>
            <div>
              <strong>CA Workspace</strong>
              <span>Administrator</span>
            </div>
          </div>
        </header>

        <section className="welcome">
          <div>
            <p className="eyebrow">INVOICE MANAGEMENT</p>
            <h2>Welcome to your invoice workspace.</h2>
            <p>
              Upload GST invoices and automatically extract important invoice
              information.
            </p>
          </div>
          <div className="welcome-icon">📄</div>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <span className="stat-label">Processing status</span>
            <strong>{loading ? "Processing..." : "Ready"}</strong>
            <span className="stat-foot">PDF extraction service</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Current upload</span>
            <strong>{file ? "1 file" : "0 files"}</strong>
            <span className="stat-foot">Selected invoice</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Extraction result</span>
            <strong>{data ? "Complete" : "Waiting"}</strong>
            <span className="stat-foot">Structured invoice data</span>
          </div>
        </section>

        <section className="panel upload-panel" id="upload">
          <div className="section-heading">
            <div>
              <p className="eyebrow">DOCUMENT INTAKE</p>
              <h2>Upload an invoice</h2>
              <p>Select a PDF invoice to extract its details automatically.</p>
            </div>
            <span className="file-badge">PDF · Max 10 MB</span>
          </div>

          <form onSubmit={handleUpload}>
            <label
              className={`dropzone ${dragActive ? "drag-active" : ""}`}
              onDragOver={(event) => {
                event.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(event) => {
                event.preventDefault();
                setDragActive(false);
                handleFileChange(event.dataTransfer.files[0]);
              }}
            >
              <input
                type="file"
                accept=".pdf,application/pdf"
                onChange={(event) =>
                  handleFileChange(event.target.files[0])
                }
              />
              <div className="upload-icon">↑</div>
              <strong>Drag and drop your invoice here</strong>
              <span>or click to browse files from your computer</span>
              <small>PDF documents only · Maximum file size 10 MB</small>
            </label>

            {file && (
              <div className="selected-file">
                <span className="pdf-icon">PDF</span>
                <div className="selected-file-info">
                  <strong>{file.name}</strong>
                  <span>{(file.size / 1024).toFixed(1)} KB</span>
                </div>
                <button
                  type="button"
                  className="remove-file"
                  onClick={() => {
                    setFile(null);
                    setInvoice(null);
                    setError("");
                  }}
                >
                  Remove
                </button>
              </div>
            )}

            {error && <div className="error-message">{error}</div>}

            <button
              className="upload-button"
              type="submit"
              disabled={!file || loading}
            >
              {loading ? "Processing invoice..." : "Upload and Extract Invoice"}
              {!loading && <span>→</span>}
            </button>
          </form>
        </section>

        {invoice && data && (
          <section className="panel results-panel" id="results">
            <div className="result-header">
              <div>
                <p className="eyebrow">EXTRACTION RESULTS</p>
                <h2>Invoice details</h2>
                <p>{invoice.original_filename}</p>
              </div>
              <span className="success-badge">✓ Extraction complete</span>
            </div>

            <div className="invoice-number">
              <span>Invoice number</span>
              <strong>{data.invoice_number || "Not detected"}</strong>
            </div>

            <div className="details-grid">
              <div className="detail-item">
                <span>Supplier name</span>
                <strong>{data.supplier_name || "Not detected"}</strong>
              </div>
              <div className="detail-item">
                <span>Supplier GSTIN</span>
                <strong>{data.supplier_gstin || "Not detected"}</strong>
              </div>
              <div className="detail-item">
                <span>Buyer name</span>
                <strong>{data.buyer_name || "Not detected"}</strong>
              </div>
              <div className="detail-item">
                <span>Buyer GSTIN</span>
                <strong>{data.buyer_gstin || "Not detected"}</strong>
              </div>
              <div className="detail-item">
                <span>Invoice date</span>
                <strong>{data.invoice_date || "Not detected"}</strong>
              </div>
              <div className="detail-item">
                <span>GST rate</span>
                <strong>{data.gst_rate ? `${data.gst_rate}%` : "Not detected"}</strong>
              </div>
            </div>

            <h3 className="amount-heading">Tax and amount breakdown</h3>

            <div className="amount-list">
              <div>
                <span>Taxable value</span>
                <strong>{formatCurrency(data.taxable_value)}</strong>
              </div>
              <div>
                <span>CGST</span>
                <strong>{formatCurrency(data.cgst_amount)}</strong>
              </div>
              <div>
                <span>SGST</span>
                <strong>{formatCurrency(data.sgst_amount)}</strong>
              </div>
              <div>
                <span>IGST</span>
                <strong>{formatCurrency(data.igst_amount)}</strong>
              </div>
              <div>
                <span>Total tax</span>
                <strong>{formatCurrency(data.total_tax)}</strong>
              </div>
              <div className="grand-total">
                <span>Grand total</span>
                <strong>{formatCurrency(data.total_amount)}</strong>
              </div>
            </div>

            {data.missing_fields?.length > 0 && (
              <p className="warning-message">
                Some fields could not be extracted:{" "}
                {data.missing_fields.join(", ")}
              </p>
            )}
          </section>
        )}

        <footer className="footer">
          GST Invoice Inbox · Extract. Validate. Review. Export.
        </footer>
      </main>
    </div>
  );
}

export default App;
