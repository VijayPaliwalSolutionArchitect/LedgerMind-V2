import React, { useState, useEffect } from 'react'

export default function ExceptionQueuePage() {
  const [exceptions, setExceptions] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchExceptions()
  }, [])

  const fetchExceptions = async () => {
    try {
      const res = await fetch('/api/invoices?stp_status=EXCEPTION_QUEUE')
      if (res.ok) {
        setExceptions(await res.json())
      }
    } catch (e) {
      console.error(e)
    }
  }

  const handleAction = async (invoiceId, action) => {
    setLoading(true)
    try {
      await fetch(`/api/invoices/${invoiceId}/exception-action`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: action,
          notes: `CPA resolution via dashboard: ${action}`
        })
      })
      fetchExceptions()
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="glass-panel" style={{ padding: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <h2 style={{ fontSize: '18px', fontWeight: '700' }}>⚠️ Human Exception Review Queue</h2>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Invoices intercepted due to low OCR confidence, tax math discrepancy, or non-whitelisted vendor.
          </p>
        </div>
        <button onClick={fetchExceptions} className="btn-outline" style={{ fontSize: '12px' }}>Refresh</button>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {exceptions.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#10b981' }}>
            <span style={{ fontSize: '32px' }}>✓</span>
            <p style={{ marginTop: '8px', fontWeight: '600' }}>Exception queue is clear! All documents passed Straight-Through Processing.</p>
          </div>
        ) : (
          exceptions.map((inv) => (
            <div key={inv.invoice_id} style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(244,63,94,0.3)', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <span className="mono" style={{ fontWeight: '700', fontSize: '15px', color: '#fb7185' }}>{inv.invoice_number}</span>
                  <span style={{ marginLeft: '12px', color: 'var(--text-muted)', fontSize: '13px' }}>Vendor: {inv.vendor_name || inv.vendor_id}</span>
                </div>
                <div style={{ display: 'flex', gap: '10px' }}>
                  <button onClick={() => handleAction(inv.invoice_id, 'APPROVE')} disabled={loading} className="btn-primary" style={{ fontSize: '12px', padding: '6px 14px' }}>
                    ✓ Approve & Post GL
                  </button>
                  <button onClick={() => handleAction(inv.invoice_id, 'REJECT')} disabled={loading} className="btn-outline" style={{ borderColor: 'rgba(244,63,94,0.4)', color: '#fb7185', fontSize: '12px', padding: '6px 14px' }}>
                    ✕ Reject Document
                  </button>
                </div>
              </div>

              <div style={{ marginTop: '14px', display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', fontSize: '12px' }}>
                <div><span style={{ color: 'var(--text-muted)' }}>Subtotal:</span> ₹{Number(inv.subtotal).toLocaleString()}</div>
                <div><span style={{ color: 'var(--text-muted)' }}>Tax (18%):</span> ₹{Number(inv.tax_amount).toLocaleString()}</div>
                <div><span style={{ color: 'var(--text-muted)' }}>Total:</span> ₹{Number(inv.total_amount).toLocaleString()}</div>
                <div><span style={{ color: 'var(--text-muted)' }}>Confidence:</span> {(inv.confidence_score * 100).toFixed(0)}%</div>
              </div>

              {inv.notes && (
                <div style={{ marginTop: '12px', padding: '8px 12px', background: 'rgba(244,63,94,0.1)', borderRadius: '6px', fontSize: '12px', color: '#fda4af' }}>
                  🚩 Interception Reason: {inv.notes}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
