import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import './dashboard.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type DeviceType = Device['device_type']
type DeviceStatus = Device['status']

type DeviceTypeAnalytics = {
  device_type: DeviceType
  online_count: number
  offline_count: number
}

type DeviceAlertAnalytics = {
  device_id: string
  device_name: string
  alert_count: number
}

type LatestAlert = {
  id: number
  device_id: string
  device_name: string
  message: string
  timestamp: string
}

type DeviceAnalytics = {
  total_devices: number
  online_count: number
  offline_count: number
  device_type_counts: DeviceTypeAnalytics[]
  total_alerts: number
  alert_counts_per_device: DeviceAlertAnalytics[]
  repeated_alert_devices: DeviceAlertAnalytics[]
  latest_alerts: LatestAlert[]
}

type RegistrationForm = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

const emptyForm: RegistrationForm = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

function App() {
  const [allDevices, setAllDevices] = useState<Device[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [refreshVersion, setRefreshVersion] = useState(0)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | DeviceStatus>('all')
  const [typeFilter, setTypeFilter] = useState<'all' | DeviceType>('all')
  const [formOpen, setFormOpen] = useState(false)
  const [formData, setFormData] = useState<RegistrationForm>(emptyForm)
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const formDialog = useRef<HTMLDialogElement>(null)

  const hasFilters = search.trim() !== '' || statusFilter !== 'all' || typeFilter !== 'all'

  useEffect(() => {
    const dialog = formDialog.current
    if (!dialog) return
    if (formOpen && !dialog.open) dialog.showModal()
    if (!formOpen && dialog.open) dialog.close()
  }, [formOpen])

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoading(true)
      setError(null)
      try {
        const parameters = new URLSearchParams()
        if (search.trim()) parameters.set('search', search.trim())
        if (statusFilter !== 'all') parameters.set('status', statusFilter)
        if (typeFilter !== 'all') parameters.set('device_type', typeFilter)

        const fullResponse = await fetch('/devices', { signal: controller.signal })
        if (!fullResponse.ok) throw new Error(`Device request failed with HTTP ${fullResponse.status}`)
        const fullResult: unknown = await fullResponse.json()
        if (!Array.isArray(fullResult)) throw new Error('The device service returned an unexpected response.')

        const filteredResponse = parameters.size > 0
          ? await fetch(`/devices?${parameters.toString()}`, { signal: controller.signal })
          : null
        if (filteredResponse && !filteredResponse.ok) {
          throw new Error(`Filtered device request failed with HTTP ${filteredResponse.status}`)
        }
        const filteredResult: unknown = filteredResponse ? await filteredResponse.json() : fullResult
        if (!Array.isArray(filteredResult)) throw new Error('The filtered response was not a device list.')

        setAllDevices(fullResult as Device[])
        setDevices(filteredResult as Device[])
      } catch (requestError) {
        if (requestError instanceof Error && requestError.name === 'AbortError') return
        setError(requestError instanceof Error ? requestError.message : 'Unable to load devices.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshVersion, search, statusFilter, typeFilter])

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      setAnalyticsLoading(true)
      setAnalyticsError(null)
      try {
        const response = await fetch('/analytics/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(`Analytics request failed with HTTP ${response.status}`)
        const result = await response.json() as DeviceAnalytics
        setAnalytics(result)
      } catch (requestError) {
        if (requestError instanceof Error && requestError.name === 'AbortError') return
        setAnalyticsError(requestError instanceof Error ? requestError.message : 'Unable to load analytics.')
      } finally {
        if (!controller.signal.aborted) setAnalyticsLoading(false)
      }
    }

    void loadAnalytics()
    return () => controller.abort()
  }, [refreshVersion])

  const onlineCount = allDevices.filter((device) => device.status === 'online').length
  const offlineCount = allDevices.filter((device) => device.status === 'offline').length

  function clearFilters() {
    setSearch('')
    setStatusFilter('all')
    setTypeFilter('all')
  }

  function updateForm<K extends keyof RegistrationForm>(key: K, value: RegistrationForm[K]) {
    setFormData((current) => ({ ...current, [key]: value }))
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setSuccessMessage(null)
    const payload = {
      ...formData,
      device_id: formData.device_id.trim(),
      name: formData.name.trim(),
      ip_address: formData.ip_address.trim(),
    }
    if (!payload.device_id || !payload.name || !payload.ip_address) {
      setFormError('Complete every required field before submitting.')
      return
    }

    setSubmitting(true)
    try {
      const response = await fetch('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const body: unknown = await response.json()
      if (!response.ok) {
        const detail = typeof body === 'object' && body !== null && 'detail' in body
          ? String(body.detail)
          : `Device registration failed with HTTP ${response.status}`
        throw new Error(detail)
      }

      setFormOpen(false)
      setFormData(emptyForm)
      clearFilters()
      setSuccessMessage(`${payload.name} was added to the inventory.`)
      setRefreshVersion((version) => version + 1)
    } catch (requestError) {
      setFormError(requestError instanceof Error ? requestError.message : 'Unable to register this device.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>NetPulse</span>
        </a>
        <span className="topbar-label">NETWORK OPERATIONS</span>
        <span className="connection-state"><span /> API CONNECTED</span>
      </header>

      <main className="dashboard">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">FLEET MONITORING</p>
            <h1 id="page-title">Device inventory</h1>
            <p className="page-description">Live status across the managed network.</p>
          </div>
          <div className="heading-actions">
            <button className="refresh-button" type="button"
              onClick={() => setRefreshVersion((version) => version + 1)} disabled={loading}>
              <span aria-hidden="true">↻</span> Refresh
            </button>
            <button className="add-device-button" type="button" onClick={() => {
              setFormError(null)
              setFormOpen(true)
            }}>
              <span aria-hidden="true">+</span> Add Device
            </button>
          </div>
        </section>

        <section className="summary-grid" aria-label="Device summary">
          <article className="summary-card total-card">
            <p>Total devices</p>
            <strong>{loading && allDevices.length === 0 ? '—' : allDevices.length}</strong>
            <span>Registered in inventory</span>
          </article>
          <article className="summary-card online-card">
            <p>Online devices</p>
            <strong>{loading && allDevices.length === 0 ? '—' : onlineCount}</strong>
            <span><i /> Responding</span>
          </article>
          <article className="summary-card offline-card">
            <p>Offline devices</p>
            <strong>{loading && allDevices.length === 0 ? '—' : offlineCount}</strong>
            <span><i /> Needs attention</span>
          </article>
        </section>

        <section className="analytics-section" aria-label="Device and alert analytics">
          {analyticsError && <p className="analytics-error" role="alert">Could not load analytics: {analyticsError}</p>}
          {analyticsLoading && !analytics && !analyticsError && (
            <p className="analytics-state" role="status">Loading device and alert analytics…</p>
          )}
          {!analyticsLoading && !analytics && !analyticsError && (
            <p className="analytics-state" role="status">No analytics are available.</p>
          )}
          {analytics && (
            <div className="analytics-grid">
              <section className="analytics-panel" aria-labelledby="device-analytics-title">
                <div className="analytics-heading">
                  <div><p className="eyebrow">FLEET HEALTH</p><h2 id="device-analytics-title">Device analytics</h2></div>
                  <span>{analytics.total_devices} devices</span>
                </div>
                <div className="analytics-bars">
                  {analytics.device_type_counts.map((row) => {
                    const total = row.online_count + row.offline_count
                    const onlineWidth = total ? (row.online_count / total) * 100 : 0
                    const offlineWidth = total ? (row.offline_count / total) * 100 : 0
                    return (
                      <div className="analytics-type-row" key={row.device_type}>
                        <div className="analytics-type-label"><strong>{row.device_type}</strong><span>{total}</span></div>
                        <div className="analytics-bar" role="img" aria-label={`${row.device_type}: ${row.online_count} online, ${row.offline_count} offline`}>
                          <span className="analytics-bar-online" style={{ width: `${onlineWidth}%` }} />
                          <span className="analytics-bar-offline" style={{ width: `${offlineWidth}%` }} />
                        </div>
                        <div className="analytics-bar-legend"><span><i className="legend-online" />Online {row.online_count}</span><span><i className="legend-offline" />Offline {row.offline_count}</span></div>
                      </div>
                    )
                  })}
                </div>
              </section>

              <section className="analytics-panel alert-analytics" aria-labelledby="alert-analytics-title">
                <div className="analytics-heading">
                  <div><p className="eyebrow">EVENTS</p><h2 id="alert-analytics-title">Alert analytics</h2></div>
                  <span>{analytics.total_alerts} total alerts</span>
                </div>
                <div className="alert-counts">
                  <div><strong>{analytics.total_alerts}</strong><span>Total alerts</span></div>
                  <div><strong>{analytics.repeated_alert_devices.length}</strong><span>Repeated-alert devices</span></div>
                </div>
                <h3>Repeated alerts</h3>
                {analytics.repeated_alert_devices.length === 0 ? (
                  <p className="analytics-empty">No devices have repeated alerts.</p>
                ) : (
                  <div className="table-scroll analytics-table-scroll">
                    <table className="analytics-table"><thead><tr><th>Device</th><th>Name</th><th>Alerts</th></tr></thead>
                      <tbody>{analytics.repeated_alert_devices.map((row) => (
                        <tr key={row.device_id}><td><code>{row.device_id}</code></td><td>{row.device_name}</td><td>{row.alert_count}</td></tr>
                      ))}</tbody>
                    </table>
                  </div>
                )}
                <h3>Latest alerts</h3>
                {analytics.latest_alerts.length === 0 ? (
                  <p className="analytics-empty">No alerts recorded.</p>
                ) : (
                  <ul className="latest-alert-list">
                    {analytics.latest_alerts.map((alert) => (
                      <li key={alert.id}>
                        <span className="latest-alert-time">{new Date(alert.timestamp).toLocaleString()}</span>
                        <strong>{alert.device_name} <code>{alert.device_id}</code></strong>
                        <span>{alert.message}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          )}
        </section>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div>
              <p className="eyebrow">ASSET REGISTER</p>
              <h2 id="inventory-title">All devices</h2>
            </div>
            <span className="record-count">{loading ? 'Updating…' : `${devices.length} of ${allDevices.length} records`}</span>
          </div>
          <div className="inventory-toolbar">
            <label className="search-field">
              <span>Search devices</span>
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search name or IP address"
              />
            </label>
            <label className="filter-field">
              <span>Status</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as 'all' | DeviceStatus)}>
                <option value="all">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-field">
              <span>Device type</span>
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value as 'all' | DeviceType)}>
                <option value="all">All types</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button className="clear-filters-button" type="button" onClick={clearFilters} disabled={!hasFilters}>
              Clear Filters
            </button>
          </div>
          {successMessage && <p className="success-message" role="status">{successMessage}</p>}
          {error && (
            <div className="state-message error-message" role="alert">
              <strong>Could not load inventory</strong><span>{error}</span>
              <button type="button" onClick={() => setRefreshVersion((version) => version + 1)}>Try again</button>
            </div>
          )}
          {!error && loading && devices.length === 0 && (
            <div className="state-message" role="status" aria-live="polite">Loading device inventory…</div>
          )}
          {!error && !loading && devices.length === 0 && (
            <div className="state-message" role="status">
              {hasFilters ? 'No devices match these search and filter settings.' : 'No devices have been registered.'}
            </div>
          )}
          {devices.length > 0 && (
            <div className="table-scroll">
              <table>
                <thead><tr>
                  <th scope="col">Device ID</th><th scope="col">Name</th>
                  <th scope="col">Type</th><th scope="col">IP address</th><th scope="col">Status</th>
                </tr></thead>
                <tbody>{devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><code>{device.device_id}</code></td>
                    <td className="device-name">{device.name}</td>
                    <td><span className={`device-type ${device.device_type}`}>{device.device_type}</span></td>
                    <td className="ip-address">{device.ip_address}</td>
                    <td><span className={`status-pill ${device.status}`}><i aria-hidden="true" />{device.status}</span></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </section>
        <footer className="page-footer">
          <span>NETPULSE OPERATIONS</span><span>Inventory is read directly from the FastAPI service.</span>
        </footer>
      </main>

      <dialog className="form-dialog" ref={formDialog} aria-labelledby="form-title"
        onCancel={(event) => { event.preventDefault(); setFormOpen(false) }}>
        <form className="registration-form" onSubmit={submitDevice}>
          <div className="form-heading">
            <div>
              <p className="eyebrow">DEVICE MANAGEMENT</p>
              <h2 id="form-title">Add device</h2>
            </div>
            <button className="close-dialog" type="button" aria-label="Close form" onClick={() => setFormOpen(false)}>×</button>
          </div>
          <p className="form-description">Enter the device details to add it to the network inventory.</p>
          <label className="form-field">
            <span>Device ID <b>*</b></span>
            <input required value={formData.device_id} onChange={(event) => updateForm('device_id', event.target.value)} placeholder="e.g. RTR-106" />
          </label>
          <label className="form-field">
            <span>Device name <b>*</b></span>
            <input required value={formData.name} onChange={(event) => updateForm('name', event.target.value)} placeholder="e.g. Chennai-Edge-Router" />
          </label>
          <div className="form-row">
            <label className="form-field">
              <span>Device type <b>*</b></span>
              <select required value={formData.device_type} onChange={(event) => updateForm('device_type', event.target.value as DeviceType)}>
                <option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option>
              </select>
            </label>
            <label className="form-field">
              <span>Status</span>
              <select value={formData.status} onChange={(event) => updateForm('status', event.target.value as DeviceStatus)}>
                <option value="online">Online</option><option value="offline">Offline</option>
              </select>
            </label>
          </div>
          <label className="form-field">
            <span>IPv4 address <b>*</b></span>
            <input required inputMode="decimal" pattern="(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])(?:\.(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])){3}"
              title="Enter a valid IPv4 address" value={formData.ip_address}
              onChange={(event) => updateForm('ip_address', event.target.value)} placeholder="192.168.80.10" />
          </label>
          {formError && <p className="form-error" role="alert">{formError}</p>}
          <div className="form-actions">
            <button className="cancel-button" type="button" onClick={() => setFormOpen(false)} disabled={submitting}>Cancel</button>
            <button className="add-device-button" type="submit" disabled={submitting}>
              {submitting ? 'Adding…' : 'Add Device'}
            </button>
          </div>
        </form>
      </dialog>
    </div>
  )
}

export default App
