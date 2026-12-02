import { fmtLarge, fmtMoney, fmtNumber, fmtPercent, lynchVerdict } from '../utils/format'

describe('format helpers', () => {
  it('formats numbers and handles missing values', () => {
    expect(fmtNumber(12.345)).toBe('12.35')
    expect(fmtNumber(null)).toBe('—')
    expect(fmtNumber(NaN)).toBe('—')
  })
  it('adds a sign to percentages', () => {
    expect(fmtPercent(19.15)).toBe('+19.15%')
    expect(fmtPercent(-42.86)).toBe('-42.86%')
    expect(fmtPercent(undefined)).toBe('—')
  })
  it('formats money and large values', () => {
    expect(fmtMoney(200)).toBe('$200.00')
    expect(fmtLarge(3.1e12)).toBe('$3.10T')
    expect(fmtLarge(-4.5e9)).toBe('-$4.50B')
    expect(fmtLarge(12e6)).toBe('$12.00M')
  })
  it('gives a Lynch verdict', () => {
    expect(lynchVerdict({ lynch_pass: true }).tone).toBe('good')
    expect(lynchVerdict({ lynch_pass: false }).tone).toBe('bad')
    expect(lynchVerdict({ lynch_pass: null }).tone).toBe('neutral')
  })
})
