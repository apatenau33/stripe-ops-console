const WS_URL = import.meta.env.VITE_WS_URL || "ws://127.0.0.1:8000";

/**
 * Opens a WebSocket to receive live payment events for the signed-in user.
 * Returns a cleanup function to close the connection.
 */
export function subscribeToPayments(token, onEvent) {
  if (!token) return () => {};

  const socket = new WebSocket(`${WS_URL}/ws/payments?token=${encodeURIComponent(token)}`);

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onEvent(data);
    } catch {
      // ignore malformed frames
    }
  };

  return () => socket.close();
}
