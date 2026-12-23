import { useCallback, useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";
const CLIENT_ID = 1;

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

function Status({ value }) {
  const normalized = String(value || "pending").toLowerCase();

  return (
    <span className={`status status-${normalized.replaceAll("_", "-")}`}>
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
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState("");
  const [form, setForm] = useState({});

  const request = async (path, options = {}) => {
    const response = await fetch(`${API}${path}`, options);
    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(result.detail || "The request could not be completed.");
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
      setForm(result.invoice);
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
        (filter === "pending" && invoice.review_status === "pending") ||
        (filter === "reviewed" && invoice.review_status === "reviewed") ||
        (filter === "issues" && Number(invoice.unresolved_issue_count) > 0);

      const text =
        `${invoice.invoice_number || ""} ${invoice.supplier_name || ""}`.toLowerCase();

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
    (total, invoice) => total + Number(invoice.unresolved_issue_count || 0),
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
      await request(`/api/invoices/${selected}?client_id=${CLIENT_ID}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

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

  const formatDate = (value) => {
    if (!value) return "—";
    return String(value).slice(0, 10);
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

      setNotice(`${format.toUpperCase()} export downloaded successfully.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting("");
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">GST</div>

          <div>
            <strong>Invoice Inbox</strong>
            <span>CA Firm Workspace</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <a href="#dashboard" className="nav-item active">
          ▦ Dashboard
        </a>

        <a href="#upload" className="nav-item">
          ⇧ Upload invoices
        </a>

        <a href="#queue" className="nav-item">
          ▤ Review queue
        </a>

        <div className="sidebar-bottom">
          <div className="security-card">
            <strong>Secure workspace</strong>
            <p>
              Manage, validate and review GST invoices in one place.
            </p>
          </div>

          <small>GST Invoice Inbox · v1.0.0</small>
        </div>
      </aside>

      <main className="main">
        <header className="topbar" id="dashboard">
          <div>
            <p className="breadcrumb">Workspace / Dashboard</p>
            <h1>GST Invoice Dashboard</h1>
            <p className="subheading">
              Manage and review your firm's invoices.
            </p>
          </div>

          <div className="profile">
            <div className="avatar">CA</div>

            <div>
              <strong>CA Workspace</strong>
              <span>Administrator</span>
            </div>
          </div>
        </header>

        {error && <div className="alert error">{error}</div>}
        {notice && <div className="alert success">{notice}</div>}

        <section className="welcome">
          <div>
            <span className="welcome-label">INVOICE MANAGEMENT</span>
            <h2>Your GST invoice workspace</h2>
            <p>
              Upload invoices, review extracted information and manage
              validation issues.
            </p>
          </div>

          <div className="welcome-symbol">GST</div>
        </section>

        <section className="stats-grid">
          <article className="stat-card">
            <span>Total invoices</span>
            <strong>{invoices.length}</strong>
            <small>Invoices in this workspace</small>
          </article>

          <article className="stat-card">
            <span>Pending review</span>
            <strong>{pendingCount}</strong>
            <small>Waiting for review</small>
          </article>

          <article className="stat-card">
            <span>Reviewed</span>
            <strong>{reviewedCount}</strong>
            <small>Completed reviews</small>
          </article>

          <article className="stat-card">
            <span>Unresolved issues</span>
            <strong>{issueCount}</strong>
            <small>Validation findings</small>
          </article>
        </section>

        <section className="panel" id="upload">
          <div className="section-heading">
            <div>
              <span className="eyebrow">DOCUMENT INTAKE</span>
              <h2>Upload an invoice</h2>
              <p>
                Select a PDF or image invoice for automatic processing.
              </p>
            </div>

            <span className="file-badge">PDF · JPG · PNG · Max 10 MB</span>
          </div>

          <form onSubmit={handleUpload}>
            <label className="dropzone">
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                onChange={(event) =>
                  setFile(event.target.files?.[0] || null)
                }
              />

              <span className="upload-symbol">↑</span>
              <strong>Choose an invoice file</strong>
              <span>Click to browse PDF, JPG, JPEG or PNG files</span>
              <small>Maximum file size: 10 MB</small>
            </label>

            {file && (
              <div className="selected-file">
                <span>{file.name}</span>

                <button
                  type="button"
                  className="text-button"
                  onClick={() => setFile(null)}
                >
                  Remove
                </button>
              </div>
            )}

            <button
              className="primary-button"
              disabled={!file || uploading}
            >
              {uploading
                ? "Processing invoice..."
                : "Upload and process invoice"}
            </button>
          </form>
        </section>

        <section className="panel" id="queue">
          <div className="section-heading queue-heading">
            <div>
              <span className="eyebrow">WORK MANAGEMENT</span>
              <h2>Invoice review queue</h2>
              <p>
                Select an invoice to view details and validation findings.
              </p>
            </div>

            <div className="details-actions">
              <button
                type="button"
                className="secondary-button"
                onClick={() => downloadExport("csv")}
                disabled={exporting !== ""}
              >
                {exporting === "csv"
                  ? "Downloading CSV..."
                  : "Download CSV"}
              </button>

              <button
                type="button"
                className="primary-small"
                onClick={() => downloadExport("excel")}
                disabled={exporting !== ""}
              >
                {exporting === "excel"
                  ? "Downloading Excel..."
                  : "Download Excel"}
              </button>

              <button
                type="button"
                className="secondary-button"
                onClick={loadInvoices}
                disabled={loading}
              >
                {loading ? "Refreshing..." : "↻ Refresh"}
              </button>
            </div>
          </div>

          <div className="toolbar">
            <input
              className="search-input"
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

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Supplier</th>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Review status</th>
                  <th>Issues</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {visibleInvoices.map((invoice) => (
                  <tr
                    key={invoice.id}
                    className={
                      selected === invoice.id ? "selected-row" : ""
                    }
                  >
                    <td>
                      <strong>
                        {invoice.invoice_number || "Not detected"}
                      </strong>
                      <small>ID: {invoice.id}</small>
                    </td>

                    <td>{invoice.supplier_name || "Unknown supplier"}</td>
                    <td>{formatDate(invoice.invoice_date)}</td>
                    <td>{money(invoice.total_amount)}</td>

                    <td>
                      <Status value={invoice.review_status} />
                    </td>

                    <td>
                      <span
                        className={
                          Number(invoice.unresolved_issue_count)
                            ? "issue-count"
                            : "no-issues"
                        }
                      >
                        {invoice.unresolved_issue_count || 0}
                      </span>
                    </td>

                    <td>
                      <button
                        type="button"
                        className="table-button"
                        onClick={() => loadDetails(invoice.id)}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}

                {!loading && visibleInvoices.length === 0 && (
                  <tr>
                    <td colSpan="7" className="empty">
                      No invoices found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {details && details.invoice && (
          <section className="panel details-panel">
            <div className="section-heading">
              <div>
                <span className="eyebrow">INVOICE DETAILS</span>
                <h2>{details.invoice.invoice_number}</h2>
                <p>
                  Invoice ID: {details.invoice.id} · Document ID:{" "}
                  {details.invoice.document_id}
                </p>
              </div>

              <Status value={details.invoice.review_status} />
            </div>

            <div className="details-actions">
              {!editing ? (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setEditing(true)}
                >
                  Edit invoice
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    className="primary-small"
                    onClick={saveInvoice}
                    disabled={saving}
                  >
                    {saving ? "Saving..." : "Save changes"}
                  </button>

                  <button
                    type="button"
                    className="secondary-button"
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
                  type="button"
                  className="review-button"
                  onClick={() => markReviewed(details.invoice.id)}
                >
                  Mark as reviewed
                </button>
              )}
            </div>

            <form className="edit-grid" onSubmit={saveInvoice}>
              {[
                ["supplier_name", "Supplier name", "text"],
                ["supplier_gstin", "Supplier GSTIN", "text"],
                ["buyer_name", "Buyer name", "text"],
                ["buyer_gstin", "Buyer GSTIN", "text"],
                ["invoice_number", "Invoice number", "text"],
                ["invoice_date", "Invoice date", "date"],
                ["taxable_value", "Taxable value", "number"],
                ["cgst_amount", "CGST", "number"],
                ["sgst_amount", "SGST", "number"],
                ["igst_amount", "IGST", "number"],
                ["total_tax", "Total tax", "number"],
                ["total_amount", "Grand total", "number"],
              ].map(([field, label, type]) => (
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

            <h3 className="subsection-title">Validation findings</h3>

            {(details.validation_issues || []).length === 0 ? (
              <p className="empty">
                No validation findings recorded for this invoice.
              </p>
            ) : (
              <div className="issues-list">
                {details.validation_issues.map((issue) => (
                  <article className="issue-card" key={issue.id}>
                    <div>
                      <strong>
                        {issue.rule_name || issue.rule_code}
                      </strong>

                      <p>{issue.message}</p>

                      <small>
                        {issue.field_name || "General"} · {issue.severity} ·{" "}
                        {issue.status}
                      </small>

                      {issue.is_resolved && (
                        <Status value="resolved" />
                      )}
                    </div>

                    {!issue.is_resolved && (
                      <button
                        type="button"
                        className="secondary-button"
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

        <footer>
          GST Invoice Inbox · Extract. Validate. Review. Export.
        </footer>
      </main>
    </div>
  );
}

export default App;