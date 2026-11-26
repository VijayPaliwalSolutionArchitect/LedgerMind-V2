import React, { useState } from 'react'

export default function TaxCompliancePage() {
  const [gstinInput, setGstinInput] = useState('27AABCA1234F1Z5')
  const [validationResult, setValidationResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleValidate = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/vendors/validate-gstin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ gstin: gstinInput })
      })
      const data = await res.json()
      setValidationResult(data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1.8fr', gap: '24px' }}>
      {/* Interactive GSTIN & PAN Validator */}
      <div className="glass-panel" style={{ padding: '24px' }}>
        <h2 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px' }}>🇮🇳 Statutory GSTIN & PAN Validator</h2>
        <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '16px' }}>
          Verifies 15-digit Indian GSTIN syntax (State Code + PAN + Entity + 'Z' + Checksum).
        </p>

        <div style={{ marginBottom: '16px' }}>
          <label style={{ display: 'block', fontSize: '12px', color: 'var(--text-muted)', marginBottom: '6px' }}>Input GSTIN</label>
          <input
            type="text"
            value={gstinInput}
            onChange={(e) => setGstinInput(e.target.value.toUpperCase())}
            style={{ width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: '#38bdf8', padding: '10px', borderRadius: '8px', fontFamily: 'var(--font-mono)', fontSize: '14px', letterSpacing: '1px' }}
          />
        </div>

        <button onClick={handleValidate} disabled={loading} className="btn-primary" style={{ width: '100%' }}>
          {loading ? 'Validating...' : 'Verify Statutory Compliance'}
        </button>

        {validationResult && (
          <div style={{ marginTop: '20px', padding: '16px', borderRadius: '8px', background: validationResult.is_valid ? 'rgba(16,185,129,0.1)' : 'rgba(244,63,94,0.1)', border: `1px solid ${validationResult.is_valid ? 'rgba(16,185,129,0.3)' : 'rgba(244,63,94,0.3)'}` }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: '700' }}>Status:</span>
              <span className={`badge ${validationResult.is_valid ? 'badge-green' : 'badge-rose'}`}>
                {validationResult.is_valid ? 'VALID STATUTORY GSTIN' : 'INVALID GSTIN'}
              </span>
            </div>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '8px' }}>{validationResult.message}</p>
            {validationResult.derived_pan && (
              <p style={{ fontSize: '13px', color: '#38bdf8', marginTop: '6px' }}>
                Derived Entity PAN: <strong className="mono">{validationResult.derived_pan}</strong>
              </p>
            )}
          </div>
        )}
      </div>

      {/* Indian GST Rate Brackets & Statutory Rules */}
      <div className="glass-panel" style={{ padding: '24px' }}>
        <h2 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px' }}>Statutory Tax Brackets & Double-Entry Rules</h2>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ padding: '12px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid var(--border-glass)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ fontWeight: '600' }}>18% Standard GST Rate (Services & Tech)</span>
              <span className="badge badge-cyan">DEFAULT</span>
            </div>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
              Applicable to Cloud Compute (AWS/GCP), AI Inference APIs, and Software Licenses. Split: 9% CGST + 9% SGST (or 18% IGST for interstate).
            </p>
          </div>

          <div style={{ padding: '12px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid var(--border-glass)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ fontWeight: '600' }}>Double-Entry Tax Invariance Equation</span>
              <span className="badge badge-green">STRICT GAAPS</span>
            </div>
            <p className="mono" style={{ fontSize: '12px', color: '#34d399', marginTop: '4px' }}>
              DR 5010 (Expense) ₹Subtotal + DR 1100 (Input GST) ₹Tax == CR 2010 (Trade Payable) ₹Total
            </p>
          </div>

          <div style={{ padding: '12px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid var(--border-glass)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ fontWeight: '600' }}>Input Tax Credit (ITC) Safeguard</span>
              <span className="badge badge-amber">AUDIT RULE</span>
            </div>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
              Invoices failing statutory GSTIN validation are flagged for withholding tax credit to prevent government penalty audits.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
