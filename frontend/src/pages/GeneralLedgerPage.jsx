import React, { useState, useEffect } from 'react'

export default function GeneralLedgerPage() {
  const [entries, setEntries] = useState([])
  const [trialBalance, setTrialBalance] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [resEntries, resTb] = await Promise.all([
        fetch('/api/journal/entries?limit=25'),
        fetch('/api/journal/trial-balance')
      ])
      if (resEntries.ok) setEntries(await resEntries.json())
      if (resTb.ok) setTrialBalance(await resTb.json())
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      {/* Trial Balance Health Bar */}
      {trialBalance && (
        <div className="glass-panel" style={{ padding: '16px 24px', marginBottom: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <span style={{ fontSize: '24px' }}>⚖️</span>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: '700' }}>Systemic Trial Balance Equilibrium</h3>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                Total Debits: ₹{trialBalance.total_debits.toLocaleString()} • Total Credits: ₹{trialBalance.total_credits.toLocaleString()} • Delta: ₹{trialBalance.delta.toFixed(4)}
              </p>
            </div>
          </div>
          <span className={`badge ${trialBalance.is_balanced ? 'badge-green' : 'badge-rose'}`} style={{ fontSize: '13px', padding: '6px 12px' }}>
            {trialBalance.is_balanced ? 'DOUBLE-ENTRY BALANCED (ZERO DELTA)' : 'IMBALANCED'}
          </span>
        </div>
      )}

      {/* General Ledger Entries */}
      <div className="glass-panel" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <h2 style={{ fontSize: '18px', fontWeight: '700' }}>General Ledger Journal Entries</h2>
          <button onClick={loadData} className="btn-outline" style={{ fontSize: '12px', padding: '4px 10px' }}>Refresh</button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {entries.length === 0 ? (
            <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '24px' }}>No journal postings found.</p>
          ) : (
            entries.map((entry) => (
              <div key={entry.entry_id} style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border-glass)', borderRadius: '8px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <span className="mono" style={{ fontWeight: '700', color: '#10b981' }}>{entry.entry_id}</span>
                    <span className="badge badge-cyan">{entry.reference_type}</span>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Date: {entry.entry_date}</span>
                  </div>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                    Posted by: <span className="mono">{entry.posted_by}</span>
                  </div>
                </div>

                <table className="table-glass">
                  <thead>
                    <tr>
                      <th>Account Code & Name</th>
                      <th>Direction</th>
                      <th style={{ textAlign: 'right' }}>Debit (₹)</th>
                      <th style={{ textAlign: 'right' }}>Credit (₹)</th>
                      <th>Memo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {entry.lines && entry.lines.map((line) => (
                      <tr key={line.line_id}>
                        <td style={{ fontWeight: '600' }}>
                          <span className="mono" style={{ color: 'var(--text-muted)', marginRight: '8px' }}>{line.account_code}</span>
                          {line.account_name}
                        </td>
                        <td>
                          <span className={`badge ${line.direction === 'DEBIT' ? 'badge-green' : 'badge-amber'}`}>
                            {line.direction}
                          </span>
                        </td>
                        <td className="mono" style={{ textAlign: 'right', color: line.direction === 'DEBIT' ? '#34d399' : 'inherit' }}>
                          {line.direction === 'DEBIT' ? `₹${Number(line.amount).toLocaleString()}` : '-'}
                        </td>
                        <td className="mono" style={{ textAlign: 'right', color: line.direction === 'CREDIT' ? '#fbbf24' : 'inherit' }}>
                          {line.direction === 'CREDIT' ? `₹${Number(line.amount).toLocaleString()}` : '-'}
                        </td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>{line.memo}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
