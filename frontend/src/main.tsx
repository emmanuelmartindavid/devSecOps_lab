import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { api, ApiError } from './api'
import type { Incident, IncidentEvent, Severity, Status, User } from './api'
import './style.css'

const severities: Severity[] = ['low', 'medium', 'high', 'critical']
const statuses: Status[] = ['open', 'investigating', 'resolved']
const message = (error: unknown) => error instanceof Error ? error.message : 'Unexpected error'
const pageSize = 20

function App() {
  const [session, setSession] = useState<{ token: string; user: User } | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    setBusy(true); setError('')
    try {
      const { access_token } = await api<{ access_token: string }>('/auth/login', undefined, 'POST', { username: data.get('username'), password: data.get('password') })
      const user = await api<User>('/auth/me', access_token)
      form.reset()
      setSession({ token: access_token, user })
    } catch (e) { setError(message(e)) } finally { setBusy(false) }
  }
  if (session) return <Workspace token={session.token} user={session.user} logout={() => setSession(null)} />
  return <main className="login"><span className="eyebrow">SECUREOPS / INCIDENT RESPONSE</span><h1>Security workspace</h1><p>Sign in to manage security incidents and review audit history.</p>
    <form onSubmit={login}><label>Username<input name="username" autoComplete="username" required maxLength={100}/></label>
      <label>Password<input type="password" name="password" autoComplete="current-password" required maxLength={1024}/></label>
      {error && <p role="alert" className="error">{error}</p>}<button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></form></main>
}
function Workspace({ token, user, logout }: { token: string; user: User; logout: () => void }) {
  const [rows, setRows] = useState<Incident[]>([])
  const [status, setStatus] = useState('')
  const [severity, setSeverity] = useState('')
  const [offset, setOffset] = useState(0)
  const [revision, setRevision] = useState(0)
  const [selected, setSelected] = useState<Incident | null>(null)
  const [history, setHistory] = useState<IncidentEvent[]>([])
  const [eventOffset, setEventOffset] = useState(0)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const writable = user.role !== 'viewer'
  function failed(e: unknown) { if (e instanceof ApiError && e.status === 401) logout(); else setError(message(e)) }
  useEffect(() => {
    const controller = new AbortController()
    const query = new URLSearchParams({ limit: String(pageSize), offset: String(offset) })
    if (status) query.set('status', status)
    if (severity) query.set('severity', severity)
    setLoading(true); setError('')
    api<Incident[]>('/incidents?' + query, token, 'GET', undefined, controller.signal)
      .then(setRows).catch(e => { if (!controller.signal.aborted) failed(e) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [token, status, severity, offset, revision])
  useEffect(() => {
    if (!selected) return
    const controller = new AbortController()
    setHistory([])
    api<IncidentEvent[]>('/incidents/' + selected.id + '/events?limit=50&offset=' + eventOffset, token, 'GET', undefined, controller.signal)
      .then(setHistory).catch(e => { if (!controller.signal.aborted) failed(e) })
    return () => controller.abort()
  }, [token, selected, eventOffset, revision])
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    setSaving(true); setError('')
    try {
      const item = await api<Incident>('/incidents', token, 'POST', { title: String(data.get('title')).trim(), severity: data.get('severity'), description: data.get('description') || null })
      form.reset(); setOffset(0); setStatus(''); setSeverity(''); setSelected(item); setEventOffset(0); setRevision(r => r + 1)
    } catch (e) { failed(e) } finally { setSaving(false) }
  }
  async function patch(item: Incident, endpoint: string, body: unknown) {
    setSaving(true); setError('')
    try {
      const updated = await api<Incident>('/incidents/' + item.id + '/' + endpoint, token, 'PATCH', body)
      setSelected(updated); setEventOffset(0); setRevision(r => r + 1)
    } catch (e) { failed(e) } finally { setSaving(false) }
  }
  const next: Status | null = selected?.status === 'open' ? 'investigating' : selected?.status === 'investigating' ? 'resolved' : user.role === 'admin' ? 'open' : null
  return <><header><strong>SecureOps</strong><span>{user.username} · {user.role}</span><button className="secondary" onClick={logout}>Sign out</button></header>
    <main className="workspace"><span className="eyebrow">OPERATIONS / INCIDENTS</span><h1>Incident queue</h1>
      {error && <p role="alert" className="error">{error}</p>}
      <section className="panel"><div className="filters"><label>Status<select value={status} onChange={e => { setStatus(e.target.value); setOffset(0) }}><option value="">All</option>{statuses.map(s => <option key={s}>{s}</option>)}</select></label>
        <label>Severity<select value={severity} onChange={e => { setSeverity(e.target.value); setOffset(0) }}><option value="">All</option>{severities.map(s => <option key={s}>{s}</option>)}</select></label><button className="secondary" onClick={() => setRevision(r => r + 1)}>Refresh</button></div>
        <div className="table-wrap"><table><thead><tr><th>ID / Incident</th><th>Severity</th><th>Status</th><th>Assignee</th></tr></thead><tbody>
          {rows.map(item => <tr key={item.id}><td><button className="link" onClick={() => { setSelected(item); setEventOffset(0) }} disabled={saving}>#{item.id} {item.title}</button></td><td><span className={'severity ' + item.severity}>{item.severity}</span></td><td>{item.status}</td><td>{item.assignee_id ?? '—'}</td></tr>)}
        </tbody></table></div>{loading ? <p role="status">Loading incidents…</p> : rows.length === 0 ? <p>No incidents on this page.</p> : null}
        <div className="pagination"><button className="secondary" disabled={offset === 0 || loading} onClick={() => setOffset(o => o - pageSize)}>Previous</button><span>Page {offset / pageSize + 1}</span><button className="secondary" disabled={rows.length < pageSize || loading} onClick={() => setOffset(o => o + pageSize)}>Next</button></div></section>
      {selected && <section className="panel"><h2>#{selected.id} {selected.title}</h2><p>{selected.description || 'No description'}</p><p>{selected.status} · {selected.severity} · Assignee {selected.assignee_id ?? 'unassigned'}</p>
        {writable && next && <button disabled={saving} onClick={() => patch(selected, 'status', { status: next })}>Move to {next}</button>}
        {writable && <form key={selected.id + ':' + selected.assignee_id} className="filters" onSubmit={e => { e.preventDefault(); const value = new FormData(e.currentTarget).get('assignee'); void patch(selected, 'assignee', { assignee_id: value ? Number(value) : null }) }}><label>Assignee user ID (blank to unassign)<input name="assignee" type="number" min={1} max={2147483647} defaultValue={selected.assignee_id ?? ''}/></label><button disabled={saving}>Update assignment</button></form>}
        <h3>Audit history</h3>{history.length ? <ul className="history">{history.map(item => <li key={item.id}><strong>{item.action}</strong> · user #{item.actor_id}<br/><small>{new Date(item.created_at).toLocaleString()}</small><pre>{item.detail}</pre></li>)}</ul> : <p>No events on this page.</p>}
        <div className="pagination"><button className="secondary" disabled={eventOffset === 0} onClick={() => setEventOffset(o => o - 50)}>Previous events</button><button className="secondary" disabled={history.length < 50} onClick={() => setEventOffset(o => o + 50)}>Next events</button><button className="secondary" onClick={() => setSelected(null)}>Close</button></div></section>}
      {writable && <section className="panel"><h2>Create incident</h2><form onSubmit={create}><label>Title<input name="title" required maxLength={200}/></label><label>Severity<select name="severity" defaultValue="medium">{severities.map(s => <option key={s}>{s}</option>)}</select></label><label>Description<textarea name="description" maxLength={10000}/></label><button disabled={saving}>Create incident</button></form></section>}
    </main></>
}
createRoot(document.getElementById('root')!).render(<App />)
