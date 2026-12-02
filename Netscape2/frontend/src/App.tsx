import { useEffect, useState } from "react";
import AddDeviceForm from "./AddDeviceForm";
import { getDevices } from "./api";
import type { Device } from "./api";

function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [inventory, setInventory] = useState<Device[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [deviceType, setDeviceType] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);

  const params = new URLSearchParams();
  if (search.trim()) params.set("search", search.trim());
  if (status) params.set("status", status);
  if (deviceType) params.set("device_type", deviceType);
  const query = params.toString();

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    async function loadDevices() {
      try {
        const [allDevices, matches] = await Promise.all([
          getDevices("", controller.signal),
          query ? getDevices(query, controller.signal) : Promise.resolve(null),
        ]);
        if (!controller.signal.aborted) {
          setInventory(allDevices);
          setDevices(matches ?? allDevices);
        }
      } catch (requestError) {
        if (!controller.signal.aborted) {
          setError(requestError instanceof Error ? requestError.message : "Unable to load devices.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadDevices();
    return () => controller.abort();
  }, [query, revision]);

  const onlineCount = inventory?.filter((device) => device.status === "online").length;
  const offlineCount = inventory?.filter((device) => device.status === "offline").length;

  return (
    <main className="dashboard">
      <header className="page-header">
        <div className="brand-mark" aria-hidden="true">NP</div>
        <div>
          <h1>NetPulse</h1>
          <p>Network Monitoring Dashboard</p>
        </div>
        <button type="button" className="primary-button add-device-button" onClick={() => setShowForm(true)}>
          + Add Device
        </button>
      </header>

      <section className="summary-grid" aria-label="Device summary">
        <SummaryCard label="Total Devices" value={inventory?.length} accent="blue" />
        <SummaryCard label="Online Devices" value={onlineCount} accent="green" />
        <SummaryCard label="Offline Devices" value={offlineCount} accent="red" />
      </section>
      {success && <p className="success-message" role="status">{success}</p>}

      <section className="inventory-panel" aria-labelledby="inventory-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">OVERVIEW</p>
            <h2 id="inventory-title">Device Inventory</h2>
          </div>
          <span className="device-count">{loading ? "Loading..." : error ? "Unavailable" : `${devices.length} devices`}</span>
        </div>

        <div className="filter-toolbar">
          <div className="search-field">
            <label htmlFor="search-devices">Search</label>
            <input id="search-devices" type="search" placeholder="Search by device name" value={search} onChange={(event) => setSearch(event.target.value)} />
          </div>
          <div>
            <label htmlFor="status-filter">Status</label>
            <select id="status-filter" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </div>
          <div>
            <label htmlFor="type-filter">Device Type</label>
            <select id="type-filter" value={deviceType} onChange={(event) => setDeviceType(event.target.value)}>
              <option value="">All</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </div>
          <button type="button" className="secondary-button" onClick={() => {
            setSearch("");
            setStatus("");
            setDeviceType("");
          }}>Clear Filters</button>
        </div>

        {loading ? (
          <p className="notice" role="status">Loading devices…</p>
        ) : error ? (
          <div className="notice error" role="alert">
            <p>{error}</p>
            <button type="button" className="secondary-button retry-button" onClick={() => setRevision((value) => value + 1)}>Retry</button>
          </div>
        ) : devices.length === 0 ? (
          <p className="notice" role="status">{query ? "No devices match your search and filters." : "No devices found. Add a device to get started."}</p>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Device ID</th>
                  <th scope="col">Device Name</th>
                  <th scope="col">Device Type</th>
                  <th scope="col">IP Address</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.id}>
                    <td className="device-id">{device.id}</td>
                    <td className="device-name">{device.name}</td>
                    <td><span className="type-pill">{device.device_type}</span></td>
                    <td className="ip-address">{device.ip_address}</td>
                    <td>
                      <span className={`status ${device.status}`}>
                        <span className="status-dot" aria-hidden="true" />
                        {device.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {showForm && (
        <AddDeviceForm
          onClose={() => setShowForm(false)}
          onCreated={(device) => {
            setShowForm(false);
            setSuccess(`${device.name} was registered successfully.`);
            setRevision((value) => value + 1);
          }}
        />
      )}
    </main>
  );
}

function SummaryCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: number | undefined;
  accent: "blue" | "green" | "red";
}) {
  return (
    <article className="summary-card">
      <div className="card-label">
        <span>{label}</span>
        <span className={`card-indicator ${accent}`} aria-hidden="true" />
      </div>
      <p className="card-value">{value ?? "\u2014"}</p>
    </article>
  );
}

export default App;
