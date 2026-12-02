import { useEffect, useState } from "react";

interface Device {
  id: string;
  name: string;
  device_type: string;
  ip_address: string;
  status: "online" | "offline";
}

function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadDevices() {
      try {
        const response = await fetch("/devices", { signal: controller.signal });
        if (!response.ok) {
          throw new Error(`Device request failed (${response.status})`);
        }
        const data: Device[] = await response.json();
        setDevices(data);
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
  }, []);

  const onlineCount = devices.filter((device) => device.status === "online").length;
  const offlineCount = devices.filter((device) => device.status === "offline").length;

  return (
    <main className="dashboard">
      <header className="page-header">
        <div className="brand-mark" aria-hidden="true">NP</div>
        <div>
          <h1>NetPulse</h1>
          <p>Network Monitoring Dashboard</p>
        </div>
      </header>

      <section className="summary-grid" aria-label="Device summary">
        <SummaryCard label="Total Devices" value={devices.length} accent="blue" />
        <SummaryCard label="Online Devices" value={onlineCount} accent="green" />
        <SummaryCard label="Offline Devices" value={offlineCount} accent="red" />
      </section>

      <section className="inventory-panel" aria-labelledby="inventory-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">OVERVIEW</p>
            <h2 id="inventory-title">Device Inventory</h2>
          </div>
          <span className="device-count">{devices.length} devices</span>
        </div>

        {loading ? (
          <p className="notice" role="status">Loading devices…</p>
        ) : error ? (
          <p className="notice error" role="alert">{error}</p>
        ) : devices.length === 0 ? (
          <p className="notice" role="status">No devices found.</p>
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
    </main>
  );
}

function SummaryCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: number;
  accent: "blue" | "green" | "red";
}) {
  return (
    <article className="summary-card">
      <div className="card-label">
        <span>{label}</span>
        <span className={`card-indicator ${accent}`} aria-hidden="true" />
      </div>
      <p className="card-value">{value}</p>
    </article>
  );
}

export default App;
