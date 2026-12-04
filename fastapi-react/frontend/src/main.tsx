import { useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { AuthProvider, useAuth } from './auth'
import { LoginPage } from './LoginPage'
import './style.css'

type Device = { device_id: string; name: string; device_type: string; ip_address: string; status: string }
type Analytics = {
  total_devices: number; online_devices: number; offline_devices: number; total_alerts: number
  by_type: { device_type: string; online: number; offline: number }[]
  repeated_alert_devices: { device_id: string; name: string; alert_count: number }[]
  latest_alerts: { device_id: string; name: string; message: string; timestamp: string }[]
}

const emptyForm = { device_id: '', name: '', device_type: 'router', ip_address: '', status: 'online' }

function Dashboard() {
  const { session, logout, request: api } = useAuth()
  const [devices, setDevices] = useState<Device[]>([])
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [filters, setFilters] = useState({ search: '', status: '', device_type: '' })
  const [form, setForm] = useState(emptyForm)
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [refresh, setRefresh] = useState(0)

  const load = useCallback(async (signal: AbortSignal) => {
    const query = new URLSearchParams()
    Object.entries(filters).forEach(([key, value]) => { if (value) query.set(key, value) })
    setLoading(true)
    setError('')
    try {
      const [list, stats] = await Promise.all([
        api<Device[]>('/devices?' + query.toString(), { signal }),
        api<Analytics>('/analytics/devices', { signal }),
      ])
      if (!signal.aborted) { setDevices(list); setAnalytics(stats) }
    } catch (failure) {
      if (!signal.aborted) setError(failure instanceof Error ? failure.message : 'Unable to reach the API.')
    } finally { if (!signal.aborted) setLoading(false) }
  }, [filters, api])

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [load, refresh])

  async function addDevice(event: React.FormEvent) {
    event.preventDefault()
    setSaving(true); setError(''); setNotice('')
    try {
      await api<Device>('/devices', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...form, name: form.name.trim(), device_id: form.device_id.trim(), ip_address: form.ip_address.trim() }) })
      setForm(emptyForm); setShowForm(false); setNotice('Device added successfully.'); setRefresh(value => value + 1)
    } catch (failure) { setError(failure instanceof Error ? failure.message : 'Unable to add device.') }
    finally { setSaving(false) }
  }

  async function changeStatus(device: Device) {
    setError(''); setNotice('')
    try {
      await api<Device>(`/devices/${encodeURIComponent(device.device_id)}/status`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: device.status === 'online' ? 'offline' : 'online' }),
      })
      setNotice('Device status updated.'); setRefresh(value => value + 1)
    } catch (failure) { setError(failure instanceof Error ? failure.message : 'Unable to update device.') }
  }

  return <main>
    <header><div><span className="eyebrow">NETWORK OPERATIONS</span><h1>NetPulse</h1><p>Device inventory and health insights</p><p>Signed in as {session?.user.username} ({session?.user.role})</p></div><div className="header-actions">{session?.user.role === 'admin' && <button onClick={() => setShowForm(value => !value)}>{showForm ? 'Close form' : '+ Add Device'}</button>}<button className="secondary" onClick={logout}>Logout</button></div></header>
    {notice && <p className="notice" role="status">{notice}</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {showForm && <section className="card"><h2>Add Device</h2><form className="form-grid" onSubmit={addDevice}>
      <label>Device ID<input required maxLength={64} pattern="[A-Za-z0-9_-]+" value={form.device_id} onChange={e => setForm({ ...form, device_id: e.target.value })} /></label>
      <label>Device name<input required maxLength={200} value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></label>
      <label>Device type<select value={form.device_type} onChange={e => setForm({ ...form, device_type: e.target.value })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
      <label>IPv4 address<input required placeholder="192.168.1.1" value={form.ip_address} onChange={e => setForm({ ...form, ip_address: e.target.value })} /></label>
      <button disabled={saving}>{saving ? 'Saving…' : 'Save device'}</button>
    </form></section>}
    <div className="stats">{[['Total Devices', analytics?.total_devices], ['Online Devices', analytics?.online_devices], ['Offline Devices', analytics?.offline_devices]].map(([label, count]) => <div className="card stat" key={label}><span>{label}</span><strong>{count ?? '—'}</strong></div>)}</div>
    <section className="card"><div className="section-title"><div><h2>Device Inventory</h2><p>Search and filter your monitored devices.</p></div></div>
      <div className="filters">
        <label>Search<input placeholder="Name or IP address" value={filters.search} onChange={e => setFilters({ ...filters, search: e.target.value })} /></label>
        <label>Status<select value={filters.status} onChange={e => setFilters({ ...filters, status: e.target.value })}><option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
        <label>Device type<select value={filters.device_type} onChange={e => setFilters({ ...filters, device_type: e.target.value })}><option value="">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
        <button className="secondary" onClick={() => setFilters({ search: '', status: '', device_type: '' })}>Clear Filters</button>
      </div>
      {loading ? <p>Loading inventory…</p> : devices.length === 0 ? <p>No devices match your filters.</p> : <div className="table-wrap"><table><thead><tr><th>ID</th><th>Name</th><th>Type</th><th>IP address</th><th>Status</th>{session?.user.role === 'admin' && <th>Action</th>}</tr></thead><tbody>{devices.map(device => <tr key={device.device_id}><td>{device.device_id}</td><td>{device.name}</td><td className="capitalize">{device.device_type}</td><td>{device.ip_address}</td><td><span className={'status ' + device.status}>{device.status}</span></td>{session?.user.role === 'admin' && <td><button className="secondary" onClick={() => changeStatus(device)}>Mark {device.status === 'online' ? 'offline' : 'online'}</button></td>}</tr>)}</tbody></table></div>}
    </section>
    <div className="analytics-grid">
      <section className="card"><h2>Device Analytics</h2><p>Online and offline devices by type.</p>{analytics?.by_type.map(group => { const total = group.online + group.offline; return <div key={group.device_type} className="bar-row"><div><strong className="capitalize">{group.device_type}</strong><span>{group.online} online · {group.offline} offline</span></div><div className="bar" aria-label={`${group.device_type}: ${group.online} online, ${group.offline} offline`}><span style={{ width: total ? `${group.online / total * 100}%` : '0%' }} /><i style={{ width: total ? `${group.offline / total * 100}%` : '0%' }} /></div></div> })}{!analytics && <p>{loading ? 'Loading analytics…' : 'Analytics unavailable.'}</p>}</section>
      <section className="card"><h2>Alert Analytics</h2><p>{analytics ? `${analytics.total_alerts} total alerts · ${analytics.repeated_alert_devices.length} devices with repeated alerts` : 'Analytics unavailable.'}</p>
        <h3>Repeated alerts</h3>{analytics?.repeated_alert_devices.length ? <ul>{analytics.repeated_alert_devices.map(item => <li key={item.device_id}>{item.name} ({item.device_id}): {item.alert_count}</li>)}</ul> : <p>No repeated alerts.</p>}
        <h3>Latest alerts</h3>{analytics?.latest_alerts.length ? <ul>{analytics.latest_alerts.map(item => <li key={item.device_id}><strong>{item.name}</strong> — {item.message}<br /><small>{new Date(item.timestamp.endsWith('Z') || item.timestamp.includes('+') ? item.timestamp : item.timestamp + 'Z').toLocaleString()}</small></li>)}</ul> : <p>No alerts yet.</p>}
      </section>
    </div>
  </main>
}

function App() {
  const { session } = useAuth()
  return session ? <Dashboard /> : <LoginPage />
}

createRoot(document.getElementById('root')!).render(<AuthProvider><App /></AuthProvider>)
