<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { toast } from "$lib/toast.svelte";

    interface JournalPreview {
        date: string;
        preview: string;
    }

    interface JournalEntry {
        date: string;
        content: string;
    }

    let entries = $state<JournalPreview[]>([]);
    let selectedDate = $state<string>(getTodayDate());
    let content = $state("");
    let loading = $state(true);
    let saving = $state(false);
    let dirty = $state(false);
    let autoSaveTimer: ReturnType<typeof setTimeout> | null = null;

    function getTodayDate(): string {
        const now = new Date();
        return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    }

    function formatDisplayDate(dateStr: string): string {
        const date = new Date(dateStr + "T00:00:00");
        const today = new Date();
        const yesterday = new Date(today);
        yesterday.setDate(yesterday.getDate() - 1);

        if (dateStr === getTodayDate()) return "Today";
        if (dateStr === formatDateStr(yesterday)) return "Yesterday";

        return date.toLocaleDateString("en-US", {
            weekday: "short",
            month: "short",
            day: "numeric",
        });
    }

    function formatDateStr(date: Date): string {
        return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
    }

    async function loadEntries() {
        try {
            entries = await api.get<JournalPreview[]>("/journal");
        } catch (e) {
            toast.error("Failed to load entries");
        }
    }

    async function loadEntry(date: string) {
        try {
            loading = true;
            const entry = await api.get<JournalEntry>(`/journal/${date}`);
            content = entry.content;
            dirty = false;
        } catch (e) {
            content = "";
        } finally {
            loading = false;
        }
    }

    async function saveEntry() {
        if (!dirty) return;

        try {
            saving = true;
            await api.put(`/journal/${selectedDate}`, { content });
            dirty = false;
            await loadEntries(); // Refresh sidebar
            toast.success("Saved");
        } catch (e) {
            toast.error("Failed to save");
        } finally {
            saving = false;
        }
    }

    function handleContentChange() {
        dirty = true;

        // Auto-save after 2 seconds of inactivity
        if (autoSaveTimer) clearTimeout(autoSaveTimer);
        autoSaveTimer = setTimeout(() => {
            saveEntry();
        }, 2000);
    }

    async function deleteEntry() {
        if (!confirm("Delete this journal entry?")) return;

        try {
            await api.del(`/journal/${selectedDate}`);
            content = "";
            dirty = false;
            await loadEntries();
            toast.success("Entry deleted");
        } catch (e) {
            toast.error("Failed to delete");
        }
    }

    function goToPreviousDay() {
        const date = new Date(selectedDate + "T00:00:00");
        date.setDate(date.getDate() - 1);
        selectDate(formatDateStr(date));
    }

    function goToNextDay() {
        const date = new Date(selectedDate + "T00:00:00");
        date.setDate(date.getDate() + 1);
        selectDate(formatDateStr(date));
    }

    function goToToday() {
        selectDate(getTodayDate());
    }

    let isMobile = $state(false);
    let showEditor = $state(false);

    function checkMobile() {
        isMobile = window.innerWidth < 768;
        if (!isMobile) {
            showEditor = true;
        } else {
            // On mobile, show editor only if explicitly selected (or maybe default to list)
            // But treating 'load' as selection?
            // Let's default to List on mobile unless date is clicked.
        }
    }

    function handleBackToList() {
        showEditor = false;
    }

    async function selectDate(date: string) {
        if (dirty) {
            await saveEntry();
        }
        selectedDate = date;
        await loadEntry(date);
        if (isMobile) showEditor = true;
    }

    onMount(() => {
        checkMobile();
        window.addEventListener("resize", checkMobile);

        loadEntries().then(() => {
            if (!isMobile) {
                loadEntry(selectedDate);
            }
        });

        return () => window.removeEventListener("resize", checkMobile);
    });
</script>

<div class="journal-page" class:mobile={isMobile}>
    <!-- Left Panel: Entry List -->
    <aside class="entries-panel" class:hidden={isMobile && showEditor}>
        <header class="panel-header">
            <h2>Journal</h2>
            <button class="today-btn" onclick={goToToday}>Today</button>
        </header>

        <div class="entries-list">
            {#if entries.length === 0}
                <div class="empty-entries">
                    <p>No entries yet</p>
                    <span>Start writing today!</span>
                </div>
            {:else}
                {#each entries as entry}
                    <button
                        class="entry-item"
                        class:selected={entry.date === selectedDate}
                        onclick={() => selectDate(entry.date)}
                    >
                        <span class="entry-date"
                            >{formatDisplayDate(entry.date)}</span
                        >
                        <span class="entry-preview"
                            >{entry.preview || "Empty entry"}</span
                        >
                    </button>
                {/each}
            {/if}
        </div>
    </aside>

    <!-- Right Panel: Editor -->
    <main class="editor-panel" class:hidden={isMobile && !showEditor}>
        <header class="editor-header">
            {#if isMobile}
                <button
                    class="back-btn"
                    onclick={handleBackToList}
                    aria-label="Back to list"
                >
                    <svg
                        width="24"
                        height="24"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                    >
                        <path d="M19 12H5M12 19l-7-7 7-7" />
                    </svg>
                </button>
            {/if}

            <div class="date-nav">
                <button onclick={goToPreviousDay} aria-label="Previous day">
                    <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                    >
                        <path d="M15 18l-6-6 6-6" />
                    </svg>
                </button>
                <span class="current-date"
                    >{formatDisplayDate(selectedDate)}</span
                >
                <button onclick={goToNextDay} aria-label="Next day">
                    <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                    >
                        <path d="M9 18l6-6-6-6" />
                    </svg>
                </button>
            </div>

            <div class="editor-actions">
                {#if saving}
                    <span class="save-status">Saving...</span>
                {:else if dirty}
                    <span class="save-status unsaved">Unsaved</span>
                {:else if content}
                    <span class="save-status">Saved</span>
                {/if}

                {#if content}
                    <button
                        class="delete-btn"
                        onclick={deleteEntry}
                        aria-label="Delete entry"
                    >
                        <svg
                            width="16"
                            height="16"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="2"
                        >
                            <path
                                d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2"
                            />
                        </svg>
                    </button>
                {/if}
            </div>
        </header>

        <div class="editor-content">
            {#if loading}
                <div class="loading-editor">
                    <div class="skeleton h-6 w-48 mb-4"></div>
                    <div class="skeleton h-4 w-full mb-2"></div>
                    <div class="skeleton h-4 w-3/4 mb-2"></div>
                    <div class="skeleton h-4 w-5/6"></div>
                </div>
            {:else}
                <textarea
                    bind:value={content}
                    oninput={handleContentChange}
                    placeholder="What's on your mind today?&#10;&#10;Write about your day, thoughts, ideas, or anything else..."
                ></textarea>
            {/if}
        </div>

        <footer class="editor-footer">
            <span class="word-count">
                {content.split(/\s+/).filter(Boolean).length} words
            </span>
            <span class="date-full">{selectedDate}</span>
        </footer>
    </main>
</div>

<style>
    .journal-page {
        display: grid;
        grid-template-columns: 280px 1fr;
        height: 100%;
        gap: 1px;
        background: #27272a;
    }

    .journal-page.mobile {
        display: block;
    }

    .entries-panel.hidden,
    .editor-panel.hidden {
        display: none;
    }

    .back-btn {
        margin-right: 0.5rem;
        background: transparent;
        border: none;
        color: #fff;
        cursor: pointer;
        padding: 4px;
        display: flex;
        align-items: center;
    }

    /* Left Panel */
    .entries-panel {
        background: #09090b;
        display: flex;
        flex-direction: column;
        height: 100%;
        overflow: hidden;
    }

    .panel-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 1rem;
        border-bottom: 1px solid #27272a;
    }

    .panel-header h2 {
        font-size: 1.125rem;
        font-weight: 600;
        color: #fff;
        margin: 0;
    }

    .today-btn {
        padding: 0.375rem 0.75rem;
        background: #3b82f6;
        border: none;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 500;
        color: #fff;
        cursor: pointer;
        transition: background 0.15s;
    }

    .today-btn:hover {
        background: #2563eb;
    }

    .entries-list {
        flex: 1;
        overflow-y: auto;
        padding: 0.5rem;
    }

    .entry-item {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        width: 100%;
        padding: 0.75rem;
        background: transparent;
        border: none;
        border-radius: 8px;
        text-align: left;
        cursor: pointer;
        transition: background 0.15s;
        margin-bottom: 0.25rem;
    }

    .entry-item:hover {
        background: #18181b;
    }

    .entry-item.selected {
        background: #1e293b;
    }

    .entry-date {
        font-size: 0.8125rem;
        font-weight: 500;
        color: #fff;
        margin-bottom: 0.25rem;
    }

    .entry-preview {
        font-size: 0.75rem;
        color: #71717a;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 100%;
    }

    .empty-entries {
        text-align: center;
        padding: 2rem 1rem;
        color: #52525b;
    }

    .empty-entries p {
        margin: 0 0 0.25rem;
        color: #71717a;
    }

    .empty-entries span {
        font-size: 0.8125rem;
    }

    /* Right Panel */
    .editor-panel {
        background: #000;
        display: flex;
        flex-direction: column;
        height: 100%;
        position: relative;
    }

    .editor-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 1rem 1.5rem;
        border-bottom: 1px solid #27272a;
    }

    .date-nav {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }

    .date-nav button {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 32px;
        height: 32px;
        background: transparent;
        border: 1px solid #27272a;
        border-radius: 6px;
        color: #71717a;
        cursor: pointer;
        transition: all 0.15s;
    }

    .date-nav button:hover {
        background: #27272a;
        color: #fff;
    }

    .current-date {
        font-size: 1rem;
        font-weight: 500;
        color: #fff;
        min-width: 100px;
        text-align: center;
    }

    .editor-actions {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }

    .save-status {
        font-size: 0.75rem;
        color: #52525b;
    }

    .save-status.unsaved {
        color: #f59e0b;
    }

    .delete-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 32px;
        height: 32px;
        background: transparent;
        border: none;
        border-radius: 6px;
        color: #71717a;
        cursor: pointer;
        transition: all 0.15s;
    }

    .delete-btn:hover {
        background: rgba(239, 68, 68, 0.1);
        color: #ef4444;
    }

    .editor-content {
        flex: 1;
        padding: 2rem;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        align-items: center;
    }

    .editor-content textarea {
        width: 100%;
        max-width: 65ch; /* Good line length */
        height: 100%;
        background: transparent;
        border: none;
        resize: none;
        font-family: "Inter", "Georgia", serif; /* Better writing font */
        font-size: 1.125rem;
        line-height: 1.8;
        color: #e4e4e7;
        outline: none;
    }

    .editor-content textarea::placeholder {
        color: #3f3f46;
        font-family: "Inter", sans-serif;
    }

    .editor-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.75rem 1.5rem;
        border-top: 1px solid #27272a;
    }

    .word-count,
    .date-full {
        font-size: 0.75rem;
        color: #52525b;
    }

    /* Loading State */
    .loading-editor {
        padding: 1rem 0;
    }

    .skeleton {
        background: #27272a;
        border-radius: 4px;
        animation: pulse 1.5s ease-in-out infinite;
    }

    @keyframes pulse {
        0%,
        100% {
            opacity: 0.4;
        }
        50% {
            opacity: 0.7;
        }
    }

    .h-6 {
        height: 24px;
    }
    .h-4 {
        height: 16px;
    }
    .w-48 {
        width: 192px;
    }
    .w-full {
        width: 100%;
    }
    .w-3\/4 {
        width: 75%;
    }
    .w-5\/6 {
        width: 83%;
    }
    .mb-4 {
        margin-bottom: 1rem;
    }
    .mb-2 {
        margin-bottom: 0.5rem;
    }
</style>
