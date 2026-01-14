# MANUAL IMPLEMENTATION GUIDE - PHASE 3: INTEGRATIONS

**Objective:** Enable bi-directional Google Calendar sync and prepare for future payment integrations.

## 1. Google Calendar Integration (Workflow 03 & 04)

### Prerequisites
- [ ] Google Cloud Project created.
- [ ] Calendar API enabled.
- [ ] OAuth2 Credentials (Client ID, Client Secret) obtained.
- [ ] n8n Credential `googleCalendarOAuth2Api` configured.

### Workflow 03: Availability Engine
**Node:** `Google Calendar: Get Busy Times`
- **Action:** `getAll`
- **Resource:** `calendar`
- **Calendar:** ID from `professionals.google_calendar_id`
- **TimeMin:** Start of range.
- **TimeMax:** End of range.
- **Return:** List of busy slots.

### Workflow 04: Booking Transaction
**Node:** `Google Calendar: Create Event`
- **Action:** `create`
- **Calendar:** ID from `professionals.google_calendar_id`
- **Summary:** "Cita AutoAgenda: [Service Name] - [User Name]"
- **Description:** "Booking ID: [UUID]"
- **Start/End:** ISO 8601 strings.

## 2. Sync Logic (The "Merger")

**Location:** Workflow 03, Node `Code: Calculate Available Slots`

The logic must merge `Postgres Schedules`, `Postgres Appointments`, and `Google Calendar Events`.

```javascript
// Pseudo-logic
const allBusySlots = [
  ...postgresAppointments.map(a => ({ start: a.start_time, end: a.end_time })),
  ...gcalEvents.map(e => ({ start: e.start.dateTime, end: e.end.dateTime }))
];

// Subtract allBusySlots from Professional Schedules
```

## 3. Testing

1.  **Auth:** Authenticate n8n with a real Google Account.
2.  **Create GCal Event:** Manually create an event in GCal for "Tomorrow 10:00 AM".
3.  **Query Availability:** Ask the bot for slots tomorrow.
4.  **Verify:** The 10:00 AM slot must be MISSING.
5.  **Book:** Book a different slot via Bot.
6.  **Verify:** Event appears in GCal immediately.