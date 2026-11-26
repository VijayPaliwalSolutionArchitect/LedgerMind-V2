import React, { useState, useEffect } from 'react'

export default function InvoiceProcessingPage() {
  const [invoices, setInvoices] = useState([])
  const [loading, setLoading] = useState(false)
  const [uploadText, setUploadText] = useState(`TAX INVOICE
Amazon Internet Services Pvt Ltd
GSTIN: 27AABCA1234F1Z5
Invoice Number: AWS-INV-9942
Date: 2026-11-26
Taxable Amount: 45000.00
GST: 8100.00
Grand Total: 53100.00`)
  const [selectedVendor, setSelectedVendor] = useState('VEND-AWS-001')
  const [result, setResult] = useState(null)

  useEffect(() => {
    fetchInvoices()
  }, [])

  const fetchInvoices = async () => {
    try {
      const res = await fetch('/api/invoices?limit=20')
      if (res.ok) {
        const data = await res.json()
        setInvoices(data)
      }
    } catch (e) {
      console.error(e)
    }
  }

  const handleProcess = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/invoices/process', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          vendor_id: selectedVendor,
          raw_text: uploadText
        })
      })
      const data = await res.json()
      setResult(data)
      fetchInvoices()
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1.8fr', gap: '24px' }}>
        {/* Ingestion & Simulation Form */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span>📄</span> Autonomous Document Ingestion
          </h2>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '6px' }}>Target Vendor Master</label>
            <select
              value={selectedVendor}
              onChange={(e) => setSelectedVendor(e.target.value)}
              style={{ width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#fff', padding: '10px', borderRadius: '8px', fontSize: '13px' }}
            >
              <option value="VEND-AWS-001">Amazon Web Services India (27AABCA1234F1Z5)</option>
              <option value="VEND-OPENAI-002">OpenAI Ireland Ltd (07AABCO5678M1ZQ)</option>
              <option value="VEND-KPMG-003">KPMG Assurance Services (29AABCK9012N1Z8)</option>
              <option value="VEND-DELL-004">Dell Technologies India (33AABCD3456P1Z1)</option>
            </select>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '6px' }}>Raw OCR Text Stream</label>
            <textarea
              rows={8}
              value={uploadText}
              onChange={(e) => setUploadText(e.target.value)}
              style={{ width: '100%', background: 'rgba(0,0,0,0.3)', border: '1px solid var(--border-glass)', color: '#a7f3d0', padding: '12px', borderRadius: '8px', fontFamily: 'var(--font-mono)', fontSize: '12px', resize: 'vertical' }}
            />
          </div>

          <button onClick={handleProcess} disabled={loading} className="btn-primary" style={{ width: '100%' }}>
            {loading ? 'Evaluating OCR & STP Gating...' : '⚡ Process Document with STP Gate'}
          </button>

          {result && (
            <div style={{ marginTop: '20px', padding: '14px', borderRadius: '8px', background: result.stp_evaluation.is_stp_qualified ? 'rgba(16,185,129,0.1)' : 'rgba(244,63,94,0.1)', border: `1px solid ${result.stp_evaluation.is_stp_qualified ? 'rgba(16,185,129,0.3)' : 'rgba(244,63,94,0.3)'}` }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: '700', fontSize: '13px' }}>STP Outcome:</span>
                <span className={`badge ${result.stp_evaluation.is_stp_qualified ? 'badge-green' : 'badge-rose'}`}>
                  {result.stp_evaluation.stp_status}
                </span>
              </div>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '8px' }}>
                Confidence: {(result.stp_evaluation.overall_confidence * 100).toFixed(1)}% (Threshold: 90%)
              </p>
              {result.journal_entry && (
                <p style={{ fontSize: '12px', color: '#34d399', marginTop: '4px' }}>
                  ✓ Double-Entry Journal Entry {result.journal_entry.entry_id} Auto-Posted!
                </p>
              )}
            </div>
          )}
        </div>

        {/* Live Master Invoices Stream */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h2 style={{ fontSize: '18px', fontWeight: '700' }}>Invoices Ledger Stream</h2>
            <button onClick={fetchInvoices} className="btn-outline" style={{ fontSize: '12px', padding: '4px 10px' }}>Refresh</button>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table className="table-glass">
              <thead>
                <tr>
                  <th>Invoice #</th>
                  <th>Vendor</th>
                  <th>Date</th>
                  <th>Total (INR)</th>
                  <th>STP Status</th>
                  <th>Reconciliation</th>
                </tr>
              </thead>
              <tbody>
                {invoices.length === 0 ? (
                  <tr><td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No invoices yet. Process a document to begin.</td></tr>
                ) : (
                  invoices.map((inv) => (
                    <tr key={inv.invoice_id}>
                      <td className="mono" style={{ fontWeight: '700', color: '#38bdf8' }}>{inv.invoice_number}</td>
                      <td>{inv.vendor_name || inv.vendor_id}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{inv.invoice_date}</td>
                      <td className="mono" style={{ fontWeight: '700' }}>₹{Number(inv.total_amount).toLocaleString()}</td>
                      <td>
                        <span className={`badge ${inv.stp_status === 'AUTO_POSTED' ? 'badge-green' : inv.stp_status === 'EXCEPTION_QUEUE' ? 'badge-rose' : 'badge-cyan'}`}>
                          {inv.stp_status}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${inv.reconciliation_status === 'FULLY_MATCHED' ? 'badge-green' : 'badge-amber'}`}>
                          {inv.reconciliation_status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
