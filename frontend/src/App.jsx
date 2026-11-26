import React, { useState } from 'react'
import Navbar from './components/Navbar'
import InvoiceProcessingPage from './pages/InvoiceProcessingPage'
import GeneralLedgerPage from './pages/GeneralLedgerPage'
import ThreeWayReconciliationPage from './pages/ThreeWayReconciliationPage'
import ExceptionQueuePage from './pages/ExceptionQueuePage'
import TaxCompliancePage from './pages/TaxCompliancePage'

export default function App() {
  const [activeTab, setActiveTab] = useState('invoices')

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} />
      <main style={{ flex: 1, padding: '24px 32px', maxWidth: '1440px', margin: '0 auto', width: '100%' }}>
        {activeTab === 'invoices' && <InvoiceProcessingPage />}
        {activeTab === 'ledger' && <GeneralLedgerPage />}
        {activeTab === 'reconciliation' && <ThreeWayReconciliationPage />}
        {activeTab === 'exceptions' && <ExceptionQueuePage />}
        {activeTab === 'tax' && <TaxCompliancePage />}
      </main>
      <footer style={{ borderTop: '1px solid var(--border-glass)', padding: '16px 32px', textAlign: 'center', fontSize: '12px', color: 'var(--text-muted)' }}>
        LedgerMind-V2 • Autonomous Financial Back-Office • Ports :8098 / :5180 • Double-Entry & STP Engine Active
      </footer>
    </div>
  )
}
