
import { useCallback, useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8001";
const CLIENT_ID = 1;

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

const dateFormat = (value) => {
  if (!value) return "—";
  return String(value).slice(0, 10);
};

function Status({ value }) {
  const normalized = String(value || "pending").toLowerCase();
  const reviewed = normalized === "reviewed" || normalized === "resolved";

  return (
    <span
      style={{
        display: "inline-block",
        padding: "6px 10px",
        borderRadius: "20px",
        fontSize: "11px",
        fontWeight: 700,
        textTransform: "capitalize",
        background: reviewed ? "#123c39" : "#493526",
        color: reviewed ? "#5df5c7" : "#ffbd83",
        border: `1px solid ${reviewed ? "#1b766d" : "#80552f"}`,
      }}
    >
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function App() {
  const [invoices, setInvoices] = useState([]);
  const [selected, setSelected] = useState(null);
  const [details, setDetails] = useState(null);
  const [file, setFile] = useState(null);

  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState("");

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});

  const request = async (path, options = {}) => {
    const response = await fetch(`${API}${path}`, options);
    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        result.detail || "The request could not be completed."
      );
    }

    return result;
  };

  const loadInvoices = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const result = await request(
        `/api/invoices?client_id=${CLIENT_ID}&limit=500`
      );

      setInvoices(result.invoices || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadDetails = async (id) => {
    setSelected(id);
    setDetails(null);
    setEditing(false);
    setError("");

    try {
      const result = await request(
        `/api/invoices/${id}?client_id=${CLIENT_ID}`
      );

      setDetails(result);
      setForm(result.invoice || {});
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadInvoices();
  }, [loadInvoices]);

  const visibleInvoices = useMemo(() => {
    return invoices.filter((invoice) => {
      const matchesFilter =
        filter === "all" ||
        (filter === "pending" &&
          invoice.review_status === "pending") ||
        (filter === "reviewed" &&
          invoice.review_status === "reviewed") ||
        (filter === "issues" &&
          Number(invoice.unresolved_issue_count) > 0);

      const text = `${invoice.invoice_number || ""} ${
        invoice.supplier_name || ""
      }`.toLowerCase();

      return matchesFilter && text.includes(search.toLowerCase());
    });
  }, [invoices, filter, search]);

  const pendingCount = invoices.filter(
    (invoice) => invoice.review_status === "pending"
  ).length;

  const reviewedCount = invoices.filter(
    (invoice) => invoice.review_status === "reviewed"
  ).length;

  const issueCount = invoices.reduce(
    (total, invoice) =>
      total + Number(invoice.unresolved_issue_count || 0),
    0
  );

  const handleUpload = async (event) => {
    event.preventDefault();

    if (!file) return;

    setUploading(true);
    setError("");
    setNotice("");

    try {
      const data = new FormData();
      data.append("file", file);
      data.append("client_id", String(CLIENT_ID));

      const result = await request("/api/invoices/upload", {
        method: "POST",
        body: data,
      });

      setNotice(result.message || "Invoice uploaded successfully.");
      setFile(null);
      event.target.reset();

      await loadInvoices();

      const invoiceId = result.processing_result?.invoice_id;

      if (invoiceId) {
        await loadDetails(invoiceId);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const updateField = (field, value) => {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const saveInvoice = async (event) => {
    event.preventDefault();

    if (!selected) return;

    setSaving(true);
    setError("");
    setNotice("");

    const fields = [
      "supplier_name",
      "supplier_gstin",
      "buyer_name",
      "buyer_gstin",
      "invoice_number",
      "invoice_date",
      "taxable_value",
      "cgst_amount",
      "sgst_amount",
      "igst_amount",
      "total_tax",
      "total_amount",
    ];

    const payload = {};

    fields.forEach((field) => {
      if (form[field] !== undefined && form[field] !== null) {
        payload[field] = form[field];
      }
    });

    try {
      await request(
        `/api/invoices/${selected}?client_id=${CLIENT_ID}`,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        }
      );

      setNotice("Invoice details saved successfully.");
      setEditing(false);

      await loadDetails(selected);
      await loadInvoices();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const markReviewed = async (id) => {
    setError("");
    setNotice("");

    try {
      await request(
        `/api/invoices/${id}/review?client_id=${CLIENT_ID}`,
        { method: "PUT" }
      );

      setNotice("Invoice marked as reviewed.");

      await loadInvoices();
      await loadDetails(id);
    } catch (err) {
      setError(err.message);
    }
  };

  const resolveIssue = async (id) => {
    setError("");
    setNotice("");

    try {
      await request(
        `/api/validations/${id}/resolve?client_id=${CLIENT_ID}`,
        { method: "PUT" }
      );

      setNotice("Validation issue marked as resolved.");

      await loadDetails(selected);
      await loadInvoices();
    } catch (err) {
      setError(err.message);
    }
  };

  const downloadExport = async (format) => {
    setError("");
    setNotice("");
    setExporting(format);

    try {
      const response = await fetch(
        `${API}/api/invoices/export/${format}?client_id=${CLIENT_ID}`
      );

      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw new Error(
          result.detail ||
            `Unable to download ${format.toUpperCase()} export.`
        );
      }

      const blob = await response.blob();
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = downloadUrl;
      link.download =
        format === "csv" ? "gst_invoices.csv" : "gst_invoices.xlsx";

      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(downloadUrl);

      setNotice(
        `${format.toUpperCase()} export downloaded successfully.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting("");
    }
  };

  const editFields = [
    ["supplier_name", "Supplier name", "text"],
    ["supplier_gstin", "Supplier GSTIN", "text"],
    ["buyer_name", "Buyer name", "text"],
    ["buyer_gstin", "Buyer GSTIN", "text"],
    ["invoice_number", "Invoice number", "text"],
    ["invoice_date", "Invoice date", "date"],
    ["taxable_value", "Taxable value", "number"],
    ["cgst_amount", "CGST amount", "number"],
    ["sgst_amount", "SGST amount", "number"],
    ["igst_amount", "IGST amount", "number"],
    ["total_tax", "Total tax", "number"],
    ["total_amount", "Grand total", "number"],
  ];

  return (
    <div className="new-app">
      <header className="new-header">
        <a href="#dashboard" className="new-brand">
          <div className="new-brand-icon">GST</div>
          <div>
            <strong>GST Invoice Box</strong>
            <small>Smart Invoice Management</small>
          </div>
        </a>

        <nav className="new-nav">
          <a href="#dashboard">Dashboard</a>
          <a href="#upload">Upload</a>
          <a href="#queue">Invoices</a>
          <a href="#exports">Export</a>
        </nav>

        <span className="workspace-pill">CA Firm Workspace</span>
      </header>

      <main className="new-workspace" id="dashboard">
        <section className="new-heading">
          <div>
            <span className="new-eyebrow">
              GST DOCUMENT MANAGEMENT SYSTEM
            </span>

            <h1>Invoice Dashboard</h1>

            <p>
              Extract, validate, review and export your GST invoices.
            </p>
          </div>

          <div className="heading-actions">
            <div>
              <strong>Administrator</strong>
              <small>CA Workspace</small>
            </div>

            <div className="workspace-avatar">CA</div>
          </div>
        </section>

        {error && (
          <div className="new-alert error">
            {error}
          </div>
        )}

        {notice && (
          <div className="new-alert success">
            {notice}
          </div>
        )}

        <section className="overview-grid">
          <article className="overview-card">
            <span>Total invoices</span>
            <strong>{invoices.length}</strong>
            <small>Invoices in your workspace</small>
          </article>

          <article className="overview-card">
            <span>Reviewed invoices</span>
            <strong>{reviewedCount}</strong>
            <small>Completed invoice reviews</small>
          </article>

          <article className="overview-card">
            <span>Pending review</span>
            <strong>{pendingCount}</strong>
            <small>
              {issueCount} unresolved validation issue(s)
            </small>
          </article>
        </section>

        <section className="new-panel upload-section" id="upload">
          <div className="new-section-heading">
            <div>
              <span className="new-eyebrow">DOCUMENT INTAKE</span>
              <h2>Upload GST Invoice</h2>
              <p>
                Upload PDF or image invoices for automatic data extraction.
              </p>
            </div>

            <span className="new-file-label">
              PDF · JPG · JPEG · PNG
            </span>
          </div>

          <form onSubmit={handleUpload}>
            <label className="new-dropzone">
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                onChange={(event) =>
                  setFile(event.target.files?.[0] || null)
                }
              />

              <span className="new-upload-icon">↑</span>

              <strong>Choose an invoice file</strong>

              <span>
                Click to browse or select a PDF or image invoice
              </span>

              <small>Maximum file size: 10 MB</small>
            </label>

            {file && (
              <div className="new-selected-file">
                <span>📄 {file.name}</span>

                <button
                  type="button"
                  onClick={() => setFile(null)}
                >
                  Remove
                </button>
              </div>
            )}

            <button
              className="new-primary-button"
              disabled={!file || uploading}
              type="submit"
            >
              {uploading
                ? "Processing invoice..."
                : "Upload and Process Invoice"}
            </button>
          </form>
        </section>

        <section className="new-panel" id="queue">
          <div className="new-section-heading">
            <div>
              <span className="new-eyebrow">WORK MANAGEMENT</span>
              <h2>Invoice Review Queue</h2>
              <p>
                View extracted invoices and manage their review status.
              </p>
            </div>

            <div className="new-export-actions" id="exports">
              <button
                className="new-secondary-button"
                type="button"
                onClick={() => downloadExport("csv")}
                disabled={exporting !== ""}
              >
                {exporting === "csv" ? "Downloading..." : "Export CSV"}
              </button>

              <button
                className="new-primary-button"
                type="button"
                onClick={() => downloadExport("excel")}
                disabled={exporting !== ""}
              >
                {exporting === "excel"
                  ? "Downloading..."
                  : "Export Excel"}
              </button>

              <button
                className="new-secondary-button"
                type="button"
                onClick={loadInvoices}
                disabled={loading}
              >
                {loading ? "Refreshing..." : "↻ Refresh"}
              </button>
            </div>
          </div>

          <div className="new-toolbar">
            <input
              type="text"
              placeholder="Search invoice number or supplier..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            <select
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            >
              <option value="all">All invoices</option>
              <option value="pending">Pending review</option>
              <option value="reviewed">Reviewed</option>
              <option value="issues">With issues</option>
            </select>
          </div>

          <div className="new-invoice-list">
            {visibleInvoices.map((invoice) => (
              <article className="new-invoice-row" key={invoice.id}>
                <div className="invoice-file-icon">GST</div>

                <div className="invoice-main-info">
                  <strong>
                    {invoice.invoice_number || "Invoice not detected"}
                  </strong>

                  <span>
                    {invoice.supplier_name || "Unknown supplier"}
                  </span>

                  <small>
                    Invoice ID: {invoice.id} ·{" "}
                    {dateFormat(invoice.invoice_date)}
                  </small>
                </div>

                <div className="invoice-amount">
                  <strong>{money(invoice.total_amount)}</strong>

                  <Status value={invoice.review_status} />

                  {Number(invoice.unresolved_issue_count) > 0 && (
                    <span className="new-issue-label">
                      {invoice.unresolved_issue_count} issue(s)
                    </span>
                  )}
                </div>

                <div className="invoice-row-actions">
                  <button
                    className="new-view-button"
                    type="button"
                    onClick={() => loadDetails(invoice.id)}
                  >
                    View details
                  </button>
                </div>
              </article>
            ))}

            {!loading && visibleInvoices.length === 0 && (
              <div className="new-empty">
                No invoices found. Upload an invoice to get started.
              </div>
            )}

            {loading && (
              <div className="new-empty">
                Loading invoices...
              </div>
            )}
          </div>
        </section>

        {details?.invoice && (
          <section className="new-panel new-details-panel">
            <div className="new-section-heading">
              <div>
                <span className="new-eyebrow">INVOICE DETAILS</span>

                <h2>
                  {details.invoice.invoice_number || "Invoice details"}
                </h2>

                <p>
                  Invoice ID: {details.invoice.id} · Document ID:{" "}
                  {details.invoice.document_id || "—"}
                </p>
              </div>

              <Status value={details.invoice.review_status} />
            </div>

            <div className="new-export-actions">
              {!editing ? (
                <button
                  className="new-secondary-button"
                  type="button"
                  onClick={() => setEditing(true)}
                >
                  Edit invoice
                </button>
              ) : (
                <>
                  <button
                    className="new-primary-button"
                    type="button"
                    disabled={saving}
                    onClick={saveInvoice}
                  >
                    {saving ? "Saving..." : "Save changes"}
                  </button>

                  <button
                    className="new-secondary-button"
                    type="button"
                    onClick={() => {
                      setForm(details.invoice);
                      setEditing(false);
                    }}
                  >
                    Cancel
                  </button>
                </>
              )}

              {details.invoice.review_status !== "reviewed" && (
                <button
                  className="new-secondary-button"
                  type="button"
                  onClick={() => markReviewed(details.invoice.id)}
                >
                  Mark as reviewed
                </button>
              )}
            </div>

            <form className="new-edit-grid" onSubmit={saveInvoice}>
              {editFields.map(([field, label, type]) => (
                <label key={field}>
                  <span>{label}</span>

                  <input
                    type={type}
                    step={type === "number" ? "0.01" : undefined}
                    value={form[field] ?? ""}
                    readOnly={!editing}
                    onChange={(event) =>
                      updateField(field, event.target.value)
                    }
                  />
                </label>
              ))}
            </form>

            <h3 className="new-subtitle">
              Validation Findings
            </h3>

            {(details.validation_issues || []).length === 0 ? (
              <div className="new-empty">
                No validation findings recorded for this invoice.
              </div>
            ) : (
              <div className="new-issues-list">
                {details.validation_issues.map((issue) => (
                  <article className="new-issue-card" key={issue.id}>
                    <div>
                      <strong>
                        {issue.rule_name || issue.rule_code}
                      </strong>

                      <p>{issue.message}</p>

                      <small>
                        {issue.field_name || "General"} ·{" "}
                        {issue.severity} · {issue.status}
                      </small>

                      {issue.is_resolved && (
                        <Status value="resolved" />
                      )}
                    </div>

                    {!issue.is_resolved && (
                      <button
                        className="new-secondary-button"
                        type="button"
                        onClick={() => resolveIssue(issue.id)}
                      >
                        Resolve
                      </button>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        <footer className="new-footer">
          GST Invoice Box · Extract. Validate. Review. Export.
          <br />
          Smart GST invoice management for CA firms.
        </footer>
      </main>
    </div>
  );
}

export default App;
