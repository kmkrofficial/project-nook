<script lang="ts">
    import { onMount } from "svelte";
    import NookCalendar from "$lib/components/NookCalendar.svelte";
    import { parseICS } from "$lib/caldav";
    import { transformEvents } from "$lib/utils/calendarAdapter";

    let events = $state<any[]>([]);
    let loading = $state(true);

    onMount(async () => {
        // Simulate network delay
        await new Promise((r) => setTimeout(r, 800));

        // Valid Mock ICS
        const mockICS_Real = `BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Project Nook//NONSGML Nook//EN
BEGIN:VEVENT
UID:12345
DTSTAMP:20231001T100000Z
DTSTART:20260201T100000Z
DTEND:20260201T120000Z
SUMMARY:Launch Project Nook (Refactored)
END:VEVENT
END:VCALENDAR`;

        // 1. Parse ICS to JS Objects
        const parsed = parseICS(mockICS_Real);
        // 2. Transform to Schedule-X format
        events = transformEvents(parsed);

        loading = false;
    });
</script>

<div class="h-screen bg-background text-white p-4 flex flex-col">
    <header class="mb-4 flex justify-between items-center">
        <h1 class="text-2xl font-bold">My Calendar</h1>
        <div class="text-xs text-muted">Syncing via CalDAV (Schedule-X)</div>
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
        <!-- NookCalendar Component -->
        <NookCalendar {events} />
    </div>
</div>
