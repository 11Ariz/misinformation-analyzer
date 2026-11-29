const STATUS_MAP: Record<string, { label: string; className: string }> = {
  fact_checked_false: { label: 'Fact-Checked False', className: 'badge-false' },
  disputed_by_evidence: { label: 'Disputed', className: 'badge-disputed' },
  supported_by_evidence: { label: 'Supported', className: 'badge-supported' },
  unverified: { label: 'Unverified', className: 'badge-unverified' },
  insufficient_information: { label: 'Insufficient Info', className: 'badge-unverified' },
}

export default function StatusBadge({ status }: { status: string }) {
  const s = STATUS_MAP[status] || { label: status, className: 'badge-unverified' }
  return <span className={s.className}>{s.label}</span>
}
