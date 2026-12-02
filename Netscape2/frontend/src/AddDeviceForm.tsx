import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { registerDevice } from "./api";
import type { Device } from "./api";

export default function AddDeviceForm({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated: (device: Device) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    const form = new FormData(event.currentTarget);
    const name = String(form.get("name") ?? "").trim();
    const ipAddress = String(form.get("ip_address") ?? "").trim();
    const deviceType = form.get("device_type");
    if (!name || !ipAddress) {
      setError("Device name and IP address are required.");
      return;
    }
    if (deviceType !== "router" && deviceType !== "switch" && deviceType !== "server") {
      setError("Select a valid device type.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const device = await registerDevice({ name, device_type: deviceType, ip_address: ipAddress });
      onCreated(device);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Unable to register device.");
      setSubmitting(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      className="registration-dialog"
      aria-labelledby="registration-title"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          if (!submitting) onClose();
        }
      }}
      onCancel={(event) => {
        event.preventDefault();
        if (!submitting) onClose();
      }}
    >
      <form onSubmit={submit} aria-busy={submitting}>
        <h2 id="registration-title">Add Device</h2>
        <p className="form-description">Register a network device. IDs are generated automatically; new devices start online.</p>
        <fieldset disabled={submitting}>
          <label htmlFor="device-name">Device name</label>
          <input id="device-name" name="name" required maxLength={120} autoFocus />
          <label htmlFor="device-type">Device type</label>
          <select id="device-type" name="device_type" defaultValue="router" required>
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>
          <label htmlFor="ip-address">IP address</label>
          <input
            id="ip-address"
            name="ip_address"
            required
            maxLength={45}
            placeholder="192.168.80.10"
            aria-describedby="ip-hint"
          />
          <p id="ip-hint" className="field-hint">Enter a valid IPv4 or IPv6 address.</p>
        </fieldset>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button type="button" className="secondary-button" disabled={submitting} onClick={onClose}>Cancel</button>
          <button type="submit" className="primary-button" disabled={submitting}>
            {submitting ? "Adding device..." : "Add Device"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
