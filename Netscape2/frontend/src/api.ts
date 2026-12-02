export type DeviceType = "router" | "switch" | "server";
export type DeviceStatus = "online" | "offline";

export interface Device {
  id: string;
  name: string;
  device_type: string;
  ip_address: string;
  status: DeviceStatus;
}

export interface DeviceRegistration {
  name: string;
  device_type: DeviceType;
  ip_address: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isDevice(value: unknown): value is Device {
  return isRecord(value)
    && typeof value.id === "string"
    && typeof value.name === "string"
    && typeof value.device_type === "string"
    && typeof value.ip_address === "string"
    && (value.status === "online" || value.status === "offline");
}

async function readResponse(response: Response): Promise<unknown> {
  const data: unknown = await response.json();
  if (!response.ok) {
    let message = `Device request failed (${response.status}).`;
    if (isRecord(data) && typeof data.detail === "string") {
      message = data.detail;
    } else if (isRecord(data) && Array.isArray(data.detail)) {
      message = data.detail.map((issue: unknown) => {
        if (!isRecord(issue) || typeof issue.msg !== "string") {
          return "Invalid device input.";
        }
        const field = Array.isArray(issue.loc) ? issue.loc.slice(1).join(".") : "Device";
        return `${field}: ${issue.msg}`;
      }).join(" ");
    }
    throw new Error(message);
  }
  return data;
}

export async function getDevices(query: string, signal: AbortSignal): Promise<Device[]> {
  const data = await readResponse(await fetch(`/devices${query ? `?${query}` : ""}`, { signal }));
  if (!Array.isArray(data) || !data.every(isDevice)) {
    throw new Error("The API returned an invalid device list.");
  }
  return data;
}

export async function registerDevice(payload: DeviceRegistration): Promise<Device> {
  const data = await readResponse(await fetch("/devices", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
  if (!isDevice(data)) {
    throw new Error("The API returned an invalid registration response. Refresh before retrying.");
  }
  return data;
}
