import React from 'react'

export default function Navbar({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'invoices', label: 'Document Ingestion & STP' },
    { id: 'ledger', label: 'General Ledger' },
    { id: 'reconciliation', label: '3-Way Match' },
    { id: 'exceptions', label: 'Exception Queue' },
    { id: 'tax', label: 'Tax & GSTIN Auditing' }
  ]

  return (
    <header className="glass-panel" style={{ borderRadius: 0, borderTop: 'none', borderLeft: 'none', borderRight: 'none', padding: '14px 32px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{ width: '36px', height: '36px', borderRadius: '8px', background: 'linear-gradient(135deg, #10b981 0%, #06b6d4 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: '800', color: '#000', fontSize: '18px' }}>
          LM
        </div>
        <div>
          <h1 style={{ fontSize: '16px', fontWeight: '800', letterSpacing: '-0.02em', background: 'linear-gradient(to right, #10b981, #06b6d4)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            LedgerMind-V2
          </h1>
          <p style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Autonomous Back-Office Document Automation</p>
        </div>
      </div>

      <nav style={{ display: 'flex', gap: '8px' }}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: activeTab === tab.id ? 'rgba(16, 185, 129, 0.15)' : 'transparent',
              color: activeTab === tab.id ? '#34d399' : 'var(--text-muted)',
              border: activeTab === tab.id ? '1px solid rgba(16, 185, 129, 0.4)' : '1px solid transparent',
              padding: '8px 16px',
              borderRadius: '8px',
              fontSize: '13px',
              fontWeight: '600',
              cursor: 'pointer',
              transition: 'all 0.2s ease'
            }}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <span className="badge badge-green">SYSTEM LIVE :8098</span>
      </div>
    </header>
  )
}
