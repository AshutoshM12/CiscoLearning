import { useEffect, useState } from 'react'
import './dashboard.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshVersion, setRefreshVersion] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoading(true)
      setError(null)
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(`Device request failed with HTTP ${response.status}`)
        const result: unknown = await response.json()
        if (!Array.isArray(result)) throw new Error('The device service returned an unexpected response.')
        setDevices(result as Device[])
      } catch (requestError) {
        if (requestError instanceof Error && requestError.name === 'AbortError') return
        setError(requestError instanceof Error ? requestError.message : 'Unable to load devices.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshVersion])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length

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
          <button className="refresh-button" type="button"
            onClick={() => setRefreshVersion((version) => version + 1)} disabled={loading}>
            <span aria-hidden="true">↻</span> Refresh
          </button>
        </section>

        <section className="summary-grid" aria-label="Device summary">
          <article className="summary-card total-card">
            <p>Total devices</p>
            <strong>{loading && devices.length === 0 ? '—' : devices.length}</strong>
            <span>Registered in inventory</span>
          </article>
          <article className="summary-card online-card">
            <p>Online devices</p>
            <strong>{loading && devices.length === 0 ? '—' : onlineCount}</strong>
            <span><i /> Responding</span>
          </article>
          <article className="summary-card offline-card">
            <p>Offline devices</p>
            <strong>{loading && devices.length === 0 ? '—' : offlineCount}</strong>
            <span><i /> Needs attention</span>
          </article>
        </section>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div>
              <p className="eyebrow">ASSET REGISTER</p>
              <h2 id="inventory-title">All devices</h2>
            </div>
            <span className="record-count">{loading ? 'Updating…' : `${devices.length} records`}</span>
          </div>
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
            <div className="state-message" role="status">No devices have been registered.</div>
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
    </div>
  )
}

export default App
