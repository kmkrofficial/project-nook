<script lang="ts">
    import { onMount } from "svelte";
    import NookCalendar from "$lib/components/NookCalendar.svelte";
    import EventModal from "$lib/components/EventModal.svelte";
    import { api } from "$lib/api";
    import { toast } from "$lib/toast.svelte";

    // Schedule-X expects { id, title, start, end, ... }
    // Format: "YYYY-MM-DD HH:mm" or "YYYY-MM-DD" for all-day events
    // Our API returns { uid, summary, dtstart, dtend, description, location }
    function formatDateForCalendar(isoString: string): string {
        if (!isoString) return "";
        // Handle ISO format like "2024-01-15T10:00:00Z" or "2024-01-15T10:00:00"
        // Convert to "YYYY-MM-DD HH:mm"
        try {
            const date = new Date(isoString);
            const year = date.getFullYear();
            const month = String(date.getMonth() + 1).padStart(2, "0");
            const day = String(date.getDate()).padStart(2, "0");
            const hours = String(date.getHours()).padStart(2, "0");
            const minutes = String(date.getMinutes()).padStart(2, "0");
            return `${year}-${month}-${day} ${hours}:${minutes}`;
        } catch {
            return isoString.replace("T", " ").replace("Z", "").slice(0, 16);
        }
    }

    function mapToCalendar(apiEvents: any[]) {
        return apiEvents.map((e) => ({
            id: e.uid,
            title: e.summary || "Untitled",
            start: formatDateForCalendar(e.dtstart),
            end: formatDateForCalendar(e.dtend),
            description: e.description || "",
            location: e.location || "",
            // Store original values for editing
            summary: e.summary,
            dtstart: e.dtstart,
            dtend: e.dtend,
        }));
    }

    let events = $state<any[]>([]);
    let loading = $state(true);
    let isModalOpen = $state(false);
    let selectedEvent = $state<any>(null);

    async function loadEvents() {
        try {
            loading = true;
            const data = await api.get<any[]>("/calendar/events");
            events = mapToCalendar(data);
        } catch (e: any) {
            toast.error("Failed to load events");
        } finally {
            loading = false;
        }
    }

    onMount(() => {
        loadEvents();
    });

    function handleEventClick(calendarEvent: any) {
        console.log("Calendar page received event click:", calendarEvent);
        // The event object from Schedule-X has the data we need
        selectedEvent = {
            id: calendarEvent.id,
            title: calendarEvent.title,
            summary: calendarEvent.title,
            start: calendarEvent.start,
            end: calendarEvent.end,
            description: calendarEvent.description || "",
            location: calendarEvent.location || "",
            dtstart: calendarEvent.start,
            dtend: calendarEvent.end,
        };
        isModalOpen = true;
    }

    function handleNewEvent() {
        selectedEvent = null;
        isModalOpen = true;
    }

    async function handleSave(eventData: any) {
        try {
            const payload = {
                summary: eventData.summary,
                description: eventData.description,
                location: eventData.location,
                dtstart: eventData.dtstart, // ISO
                dtend: eventData.dtend,
            };

            if (eventData.id) {
                await api.put(`/calendar/events/${eventData.id}`, payload);
                toast.success("Event updated");
            } else {
                await api.post("/calendar/events", payload);
                toast.success("Event created");
            }
            isModalOpen = false;
            await loadEvents();
        } catch (e: any) {
            console.error(e);
            toast.error("Failed to save event");
        }
    }

    async function handleDelete(eventData: any) {
        if (!confirm("Are you sure you want to delete this event?")) return;
        try {
            await api.del(`/calendar/events/${eventData.id}`);
            toast.success("Event deleted");
            isModalOpen = false;
            await loadEvents();
        } catch (e: any) {
            toast.error("Failed to delete event");
        }
    }
</script>

<div class="h-full flex flex-col">
    <header class="mb-4 flex justify-between items-center">
        <div>
            <h1 class="text-2xl font-bold text-white">My Calendar</h1>
            <div class="text-xs text-muted">Synced with Local Vault</div>
        </div>
        <button
            onclick={handleNewEvent}
            class="bg-white text-black font-bold px-4 py-2 rounded hover:bg-gray-200 transition-colors flex items-center gap-2"
        >
            <svg
                class="w-4 h-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                ><path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M12 4v16m8-8H4"
                /></svg
            >
            <span>New Event</span>
        </button>
    </header>

    <div
        class="flex-1 bg-surface border border-border rounded-lg overflow-hidden p-4 relative calendar-wrapper"
    >
        {#if loading && events.length === 0}
            <div class="absolute inset-0 flex flex-col bg-surface z-10 p-4">
                <!-- Skeleton header -->
                <div class="flex justify-between items-center mb-4">
                    <div class="skeleton h-8 w-32"></div>
                    <div class="flex gap-2">
                        <div class="skeleton h-8 w-20"></div>
                        <div class="skeleton h-8 w-20"></div>
                        <div class="skeleton h-8 w-20"></div>
                    </div>
                </div>
                <!-- Skeleton grid -->
                <div class="flex-1 grid grid-cols-7 gap-1">
                    {#each Array(35) as _}
                        <div class="skeleton h-20"></div>
                    {/each}
                </div>
            </div>
        {/if}

        <NookCalendar {events} onEventClick={handleEventClick} />
    </div>

    <EventModal
        isOpen={isModalOpen}
        event={selectedEvent}
        onClose={() => (isModalOpen = false)}
        onSave={handleSave}
        onDelete={handleDelete}
    />
</div>

<style>
    /* Ensure calendar takes full height */
    :global(.calendar-wrapper) {
        display: flex;
        flex-direction: column;
    }
</style>
