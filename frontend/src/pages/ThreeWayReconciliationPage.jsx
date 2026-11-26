import React, { useState, useEffect } from 'react'

export default function ThreeWayReconciliationPage() {
  const [matches, setMatches] = useState([])
  const [bankTxns, setBankTxns] = useState([])
  const [loading, setLoading] = useState(false)
  const [invoiceId, setInvoiceId] = useState('')
  const [invoiceAmount, setInvoiceAmount] = useState('11800')
  const [poNumber, setPoNumber] = useState('PO-2026-AWS')
  const [poAmount, setPoAmount] = useState('11800')
  const [bankAmount, setBankAmount] = useState('11800')

  useEffect(() => {
    loadReconciliationData()
  }, [])

  const loadReconciliationData = async () => {
    try {
      const [resMatches, resBank] = await Promise.all([
        fetch('/api/reconciliation/matches'),
        fetch('/api/reconciliation/bank-transactions')
      ])
      if (resMatches.ok) setMatches(await resMatches.json())
      if (resBank.ok) setBankTxns(await resBank.json())
    } catch (e) {
      console.error(e)
    }
  }

  const handleSimulateMatch = async () => {
    setLoading(true)
    try {
      // Pick existing invoice or default
      const invsRes = await fetch('/api/invoices')
      const invs = await invsRes.json()
      const targetInvId = invs.length > 0 ? invs[0].invoice_id : 'INV-SAMPLE'

      const res = await fetch('/api/reconciliation/match', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          invoice_id: targetInvId,
          invoice_amount: parseFloat(invoiceAmount),
          po_number: poNumber,
          po_amount: parseFloat(poAmount),
          bank_amount: parseFloat(bankAmount)
        })
      })
      await res.json()
      loadReconciliationData()
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '24px' }}>
        {/* Match Simulator Form */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px' }}>⚡ 3-Way Match Executor</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '4px' }}>PO Number & Amount (₹)</label>
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  value={poNumber}
                  onChange={(e) => setPoNumber(e.target.value)}
                  style={{ flex: 1, background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#fff', padding: '8px', borderRadius: '6px', fontSize: '13px' }}
                />
                <input
                  type="number"
                  value={poAmount}
                  onChange={(e) => setPoAmount(e.target.value)}
                  style={{ width: '100px', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#fff', padding: '8px', borderRadius: '6px', fontSize: '13px' }}
                />
              </div>
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '4px' }}>Invoice Amount (₹)</label>
              <input
                type="number"
                value={invoiceAmount}
                onChange={(e) => setInvoiceAmount(e.target.value)}
                style={{ width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#fff', padding: '8px', borderRadius: '6px', fontSize: '13px' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '4px' }}>Bank Disbursement Amount (₹)</label>
              <input
                type="number"
                value={bankAmount}
                onChange={(e) => setBankAmount(e.target.value)}
                style={{ width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#fff', padding: '8px', borderRadius: '6px', fontSize: '13px' }}
              />
            </div>

            <button onClick={handleSimulateMatch} disabled={loading} className="btn-primary" style={{ marginTop: '8px' }}>
              {loading ? 'Reconciling...' : 'Execute 3-Way Match'}
            </button>
          </div>
        </div>

        {/* Audit Log Table */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          <h2 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px' }}>Reconciliation Audit Trail</h2>
          <table className="table-glass">
            <thead>
              <tr>
                <th>Match ID</th>
                <th>PO Number</th>
                <th>Invoice Amt</th>
                <th>Bank Amt</th>
                <th>Status</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {matches.length === 0 ? (
                <tr><td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No matches recorded yet.</td></tr>
              ) : (
                matches.map((m) => (
                  <tr key={m.match_id}>
                    <td className="mono" style={{ color: '#06b6d4' }}>{m.match_id}</td>
                    <td>{m.po_number || 'N/A'}</td>
                    <td className="mono">₹{Number(m.invoice_amount).toLocaleString()}</td>
                    <td className="mono">₹{m.bank_amount ? Number(m.bank_amount).toLocaleString() : 'Pending'}</td>
                    <td>
                      <span className={`badge ${m.status === 'PERFECT_3WAY' ? 'badge-green' : m.status === 'AMOUNT_MISMATCH' ? 'badge-rose' : 'badge-amber'}`}>
                        {m.status}
                      </span>
                    </td>
                    <td className="mono">{(m.match_confidence * 100).toFixed(0)}%</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
