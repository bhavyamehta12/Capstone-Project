/** Display the server's SLA assessment without exposing due times. */
export function serviceLevel(ticket) {
  if (ticket.breached) return "BREACHED";
  return ticket.resolved_at ? "MET" : "WITHIN_TARGET";
}
