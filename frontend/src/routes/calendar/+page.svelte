<script lang="ts">
    import { onMount, untrack } from "svelte";
    import { api } from "$lib/api";
    import CalendarGrid from "$lib/components/calendar/CalendarGrid.svelte";
    import EventModal from "$lib/components/EventModal.svelte";
    import { toast } from "$lib/toast.svelte";

    let events = $state<any[]>([]);
    let currentDate = $state(new Date());
    let loading = $state(true);

    // Modal State
    let isModalOpen = $state(false);
    let selectedEvent = $state<any>(null);

    async function loadEvents() {
        loading = true;
        try {
            events = await api.get<any[]>("/calendar/events");
        } catch (e) {
            console.error("Failed to load events", e);
            toast.error("Failed to load events");
        } finally {
            loading = false;
        }
    }

    onMount(() => {
        loadEvents();
    });

    function openNewEvent(date?: Date) {
        selectedEvent = date ? { dtstart: date.toISOString() } : null;
        isModalOpen = true;
    }

    function openEditEvent(event: any) {
        selectedEvent = event;
        isModalOpen = true;
    }

    async function handleSaveEvent(eventData: any) {
        try {
            if (eventData.id) {
                await api.patch(`/calendar/events/${eventData.id}`, eventData);
                toast.success("Event updated");
            } else {
                await api.post("/calendar/events", eventData);
                toast.success("Event created");
            }
            isModalOpen = false;
            loadEvents();
        } catch (e: any) {
            toast.error(e.message || "Failed to save event");
        }
    }

    async function handleDeleteEvent(event: any) {
        if (!confirm("Are you sure you want to delete this event?")) return;
        try {
            await api.del(`/calendar/events/${event.id}`);
            toast.success("Event deleted");
            isModalOpen = false;
            loadEvents();
        } catch (e: any) {
            toast.error(e.message || "Failed to delete event");
        }
    }

    function nextMonth() {
        currentDate = new Date(
            currentDate.getFullYear(),
            currentDate.getMonth() + 1,
            1,
        );
    }

    function prevMonth() {
        currentDate = new Date(
            currentDate.getFullYear(),
            currentDate.getMonth() - 1,
            1,
        );
    }

    function goToToday() {
        currentDate = new Date();
    }

    const monthName = $derived(
        currentDate.toLocaleString("default", {
            month: "long",
            year: "numeric",
        }),
    );
</script>

<div class="h-full flex flex-col space-y-4">
    <div class="flex items-center justify-between">
        <div class="flex items-center gap-4">
            <h1 class="text-2xl font-bold text-white">{monthName}</h1>
            <button
                onclick={() => openNewEvent()}
                class="bg-white text-black text-xs font-bold px-3 py-1.5 rounded-md hover:bg-zinc-200 transition-colors"
            >
                + New Event
            </button>
        </div>
        <div
            class="flex items-center gap-2 bg-black border border-zinc-800 rounded-lg p-1"
        >
            <button
                onclick={prevMonth}
                class="p-2 hover:bg-zinc-900 rounded-md transition-colors text-white"
                aria-label="Previous month"
            >
                <svg
                    class="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                >
                    <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M15 19l-7-7 7-7"
                    />
                </svg>
            </button>
            <button
                onclick={goToToday}
                class="px-4 py-1.5 text-sm font-medium hover:bg-zinc-900 rounded-md transition-colors text-white border-x border-zinc-800"
            >
                Today
            </button>
            <button
                onclick={nextMonth}
                class="p-2 hover:bg-zinc-900 rounded-md transition-colors text-white"
                aria-label="Next month"
            >
                <svg
                    class="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                >
                    <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M9 5l7 7-7 7"
                    />
                </svg>
            </button>
        </div>
    </div>

    {#if loading}
        <div class="flex-1 flex items-center justify-center">
            <div
                class="animate-spin rounded-full h-8 w-8 border-b-2 border-white"
            ></div>
        </div>
    {:else}
        <div
            class="flex-1 min-h-0 bg-black border border-zinc-800 rounded-xl overflow-hidden shadow-2xl"
        >
            <CalendarGrid
                bind:currentDate
                {events}
                onDayClick={openNewEvent}
                onEventClick={openEditEvent}
            />
        </div>
    {/if}
</div>

<EventModal
    isOpen={isModalOpen}
    event={selectedEvent}
    onClose={() => (isModalOpen = false)}
    onSave={handleSaveEvent}
    onDelete={handleDeleteEvent}
/>
