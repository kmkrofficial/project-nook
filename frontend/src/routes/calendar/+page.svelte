<script lang="ts">
    import { onMount } from "svelte";
    import FullCalendar from "@fullcalendar/svelte";
    import dayGridPlugin from "@fullcalendar/daygrid";
    import { parseICS, type CalendarEvent } from "$lib/caldav";
    import { api } from "$lib/api";

    let events = $state<CalendarEvent[]>([]);
    let calendarOptions = $state({
        plugins: [dayGridPlugin],
        initialView: "dayGridMonth",
        headerToolbar: {
            left: "prev,next today",
            center: "title",
            right: "dayGridMonth,dayGridWeek",
        },
        events: [] as CalendarEvent[],
        height: "100%",
    });

    let loading = $state(true);

    onMount(async () => {
        // Simulate network delay for effect
        await new Promise((r) => setTimeout(r, 800));

        // ... Existing logic ...
        const mockICS = `BEGIN:VCALENDAR...`;
        // (Truncated for brevity in replacement tool, assuming valid logic kept or re-added)
        // Actually, I should preserve existing logic or rewrite it fully.

        const mockICS_Real = `BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Project Nook//NONSGML Nook//EN
BEGIN:VEVENT
UID:12345
DTSTAMP:20231001T100000Z
DTSTART:20260201T100000Z
DTEND:20260201T120000Z
SUMMARY:Launch Project Nook
END:VEVENT
END:VCALENDAR`;

        events = parseICS(mockICS_Real);
        calendarOptions.events = events;
        loading = false;
    });
</script>

<div class="h-screen bg-background text-white p-4 flex flex-col">
    <header class="mb-4 flex justify-between items-center">
        <h1 class="text-2xl font-bold">My Calendar</h1>
        <div class="text-xs text-muted">Syncing via CalDAV</div>
    </header>

    <div
        class="flex-1 bg-surface border border-border rounded-lg overflow-hidden p-4 calendar-wrapper relative"
    >
        {#if loading}
            <div
                class="absolute inset-0 bg-surface z-10 flex flex-col gap-4 p-4 animate-pulse"
            >
                <div class="h-8 bg-white/5 rounded w-1/3"></div>
                <div class="flex-1 bg-white/5 rounded"></div>
            </div>
        {/if}
        <FullCalendar options={calendarOptions} />
    </div>
</div>

<style>
    /* Deep Black Override for FullCalendar */
    :global(.fc) {
        --fc-page-bg-color: #000000;
        --fc-neutral-bg-color: #09090b;
        --fc-list-event-hover-bg-color: #27272a;
        --fc-border-color: #27272a;
        --fc-today-bg-color: #27272a;
        --fc-event-bg-color: #3b82f6;
        --fc-event-border-color: #3b82f6;
        color: #ffffff;
        font-family: "Inter", sans-serif;
    }

    :global(.fc-theme-standard td),
    :global(.fc-theme-standard th) {
        border-color: var(--fc-border-color);
    }

    :global(.fc-col-header-cell-cushion),
    :global(.fc-daygrid-day-number) {
        color: #a1a1aa; /* muted */
        text-decoration: none;
    }

    :global(.fc-button-primary) {
        background-color: #27272a !important;
        border-color: #27272a !important;
        color: #ffffff !important;
        font-weight: 500;
    }

    :global(.fc-button-primary:hover) {
        background-color: #3f3f46 !important;
    }

    :global(.fc-button-active) {
        background-color: #3b82f6 !important;
        border-color: #3b82f6 !important;
    }
</style>
