<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { toast } from "$lib/toast.svelte";
    import ContactModal from "$lib/components/ContactModal.svelte";

    interface ContactListItem {
        uid: string;
        name: string;
        email?: string;
        phone?: string;
    }

    interface ContactFull {
        uid: string;
        name: string;
        email?: string;
        phone?: string;
        organization?: string;
        notes?: string;
    }

    let contacts = $state<ContactListItem[]>([]);
    let selectedContact = $state<ContactFull | null>(null);
    let loading = $state(true);
    let searchQuery = $state("");
    let isModalOpen = $state(false);
    let editingContact = $state<ContactFull | null>(null);

    // Grouped contacts by first letter
    let groupedContacts = $derived(() => {
        const filtered = contacts.filter(
            (c) =>
                c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                (c.email &&
                    c.email.toLowerCase().includes(searchQuery.toLowerCase())),
        );

        const groups: Record<string, ContactListItem[]> = {};
        for (const contact of filtered) {
            const letter = contact.name[0]?.toUpperCase() || "#";
            if (!groups[letter]) groups[letter] = [];
            groups[letter].push(contact);
        }

        return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
    });

    async function loadContacts() {
        try {
            loading = true;
            contacts = await api.get<ContactListItem[]>("/contacts");
        } catch (e) {
            toast.error("Failed to load contacts");
        } finally {
            loading = false;
        }
    }

    function handleNewContact() {
        editingContact = null;
        isModalOpen = true;
    }

    function handleEditContact() {
        if (selectedContact) {
            editingContact = { ...selectedContact };
            isModalOpen = true;
        }
    }

    async function handleSaveContact(
        data: Omit<ContactFull, "uid"> & { uid?: string },
    ) {
        try {
            if (data.uid) {
                await api.put(`/contacts/${data.uid}`, data);
                toast.success("Contact updated");
            } else {
                await api.post("/contacts", data);
                toast.success("Contact created");
            }
            isModalOpen = false;
            await loadContacts();
            if (data.uid) {
                await selectContact(data.uid);
            }
        } catch (e) {
            toast.error("Failed to save contact");
        }
    }

    async function handleDeleteContact() {
        if (!selectedContact) return;
        if (!confirm(`Delete ${selectedContact.name}?`)) return;

        try {
            await api.del(`/contacts/${selectedContact.uid}`);
            toast.success("Contact deleted");
            selectedContact = null;
            await loadContacts();
        } catch (e) {
            toast.error("Failed to delete contact");
        }
    }

    function getInitials(name: string): string {
        return name
            .split(" ")
            .map((p) => p[0])
            .join("")
            .toUpperCase()
            .slice(0, 2);
    }

    function getAvatarColor(name: string): string {
        const colors = [
            "linear-gradient(135deg, #3b82f6, #1d4ed8)",
            "linear-gradient(135deg, #8b5cf6, #6d28d9)",
            "linear-gradient(135deg, #ec4899, #be185d)",
            "linear-gradient(135deg, #10b981, #047857)",
            "linear-gradient(135deg, #f59e0b, #d97706)",
        ];
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = name.charCodeAt(i) + ((hash << 5) - hash);
        }
        return colors[Math.abs(hash) % colors.length];
    }

    let isMobile = $state(false);
    let showDetail = $state(false);

    // Responsive Handlers
    function checkMobile() {
        isMobile = window.innerWidth < 768;
        if (!isMobile) {
            showDetail = true; // Always show detail on desktop
        } else {
            showDetail = !!selectedContact;
        }
    }

    onMount(() => {
        checkMobile();
        window.addEventListener("resize", checkMobile);
        loadContacts();
        return () => window.removeEventListener("resize", checkMobile);
    });

    // Modified Select
    async function selectContact(uid: string) {
        try {
            await api.get<ContactFull>(`/contacts/${uid}`).then((c) => {
                selectedContact = c;
                if (isMobile) showDetail = true;
            });
        } catch (e) {
            toast.error("Failed to load contact");
        }
    }

    function handleBackToList() {
        showDetail = false;
        selectedContact = null;
    }
</script>

<div class="contacts-page" class:mobile={isMobile}>
    <!-- Left Panel: Contact List -->
    <aside class="contact-list-panel" class:hidden={isMobile && showDetail}>
        <header class="list-header">
            <h2>Contacts</h2>
            <button
                class="add-btn"
                onclick={handleNewContact}
                aria-label="Add contact"
            >
                <svg
                    width="20"
                    height="20"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                >
                    <path d="M12 5v14M5 12h14" />
                </svg>
            </button>
        </header>

        <div class="search-box">
            <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
            >
                <circle cx="11" cy="11" r="8" />
                <path d="M21 21l-4.35-4.35" />
            </svg>
            <input
                type="text"
                placeholder="Search contacts..."
                bind:value={searchQuery}
            />
        </div>

        <div class="contact-list">
            {#if loading}
                <div class="loading-state">
                    {#each [1, 2, 3, 4, 5] as _}
                        <div class="skeleton-item">
                            <div class="skeleton w-10 h-10 rounded-full"></div>
                            <div class="skeleton-text">
                                <div class="skeleton h-4 w-24"></div>
                                <div class="skeleton h-3 w-32 mt-1"></div>
                            </div>
                        </div>
                    {/each}
                </div>
            {:else if contacts.length === 0}
                <div class="empty-state">
                    <svg
                        width="48"
                        height="48"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.5"
                    >
                        <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2" />
                        <circle cx="9" cy="7" r="4" />
                        <path
                            d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"
                        />
                    </svg>
                    <p>No contacts yet</p>
                    <button onclick={handleNewContact}
                        >Add your first contact</button
                    >
                </div>
            {:else}
                {#each groupedContacts() as [letter, group]}
                    <div class="letter-group">
                        <div class="letter-header">{letter}</div>
                        {#each group as contact}
                            <button
                                class="contact-item"
                                class:selected={selectedContact?.uid ===
                                    contact.uid}
                                onclick={() => selectContact(contact.uid)}
                            >
                                <div
                                    class="avatar"
                                    style="background: {getAvatarColor(
                                        contact.name,
                                    )}"
                                >
                                    {getInitials(contact.name)}
                                </div>
                                <div class="contact-info">
                                    <span class="name">{contact.name}</span>
                                    {#if contact.email}
                                        <span class="detail"
                                            >{contact.email}</span
                                        >
                                    {:else if contact.phone}
                                        <span class="detail"
                                            >{contact.phone}</span
                                        >
                                    {/if}
                                </div>
                            </button>
                        {/each}
                    </div>
                {/each}
            {/if}
        </div>
    </aside>

    <!-- Right Panel: Contact Detail -->
    <main class="contact-detail-panel" class:hidden={isMobile && !showDetail}>
        {#if isMobile && showDetail}
            <button class="back-btn" onclick={handleBackToList}>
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
                Back
            </button>
        {/if}

        {#if selectedContact}
            <div class="detail-card">
                <div class="detail-header">
                    <div
                        class="large-avatar"
                        style="background: {getAvatarColor(
                            selectedContact.name,
                        )}"
                    >
                        {getInitials(selectedContact.name)}
                    </div>
                    <h1>{selectedContact.name}</h1>
                    {#if selectedContact.organization}
                        <p class="org">{selectedContact.organization}</p>
                    {/if}
                </div>

                <div class="detail-sections">
                    {#if selectedContact.email}
                        <div class="detail-row">
                            <div class="row-icon">
                                <svg
                                    width="18"
                                    height="18"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    stroke-width="2"
                                >
                                    <path
                                        d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"
                                    />
                                    <path d="M22 6l-10 7L2 6" />
                                </svg>
                            </div>
                            <div class="row-content">
                                <span class="label">Email</span>
                                <a
                                    href="mailto:{selectedContact.email}"
                                    class="value">{selectedContact.email}</a
                                >
                            </div>
                        </div>
                    {/if}

                    {#if selectedContact.phone}
                        <div class="detail-row">
                            <div class="row-icon">
                                <svg
                                    width="18"
                                    height="18"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    stroke-width="2"
                                >
                                    <path
                                        d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07 19.5 19.5 0 01-6-6 19.79 19.79 0 01-3.07-8.67A2 2 0 014.11 2h3a2 2 0 012 1.72 12.84 12.84 0 00.7 2.81 2 2 0 01-.45 2.11L8.09 9.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45 12.84 12.84 0 002.81.7A2 2 0 0122 16.92z"
                                    />
                                </svg>
                            </div>
                            <div class="row-content">
                                <span class="label">Phone</span>
                                <a
                                    href="tel:{selectedContact.phone}"
                                    class="value">{selectedContact.phone}</a
                                >
                            </div>
                        </div>
                    {/if}

                    {#if selectedContact.notes}
                        <div class="detail-row notes">
                            <div class="row-icon">
                                <svg
                                    width="18"
                                    height="18"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    stroke-width="2"
                                >
                                    <path
                                        d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"
                                    />
                                    <path
                                        d="M14 2v6h6M16 13H8M16 17H8M10 9H8"
                                    />
                                </svg>
                            </div>
                            <div class="row-content">
                                <span class="label">Notes</span>
                                <p class="value notes-text">
                                    {selectedContact.notes}
                                </p>
                            </div>
                        </div>
                    {/if}
                </div>

                <div class="detail-actions">
                    <button class="edit-btn" onclick={handleEditContact}>
                        <svg
                            width="16"
                            height="16"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="2"
                        >
                            <path
                                d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"
                            />
                            <path
                                d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"
                            />
                        </svg>
                        Edit
                    </button>
                    <button class="delete-btn" onclick={handleDeleteContact}>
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
                        Delete
                    </button>
                </div>
            </div>
        {:else}
            <div class="empty-detail">
                <svg
                    width="64"
                    height="64"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1"
                >
                    <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2" />
                    <circle cx="9" cy="7" r="4" />
                    <path
                        d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"
                    />
                </svg>
                <h3>Select a contact</h3>
                <p>Choose a contact from the list to view details</p>
            </div>
        {/if}
    </main>
</div>

<ContactModal
    isOpen={isModalOpen}
    contact={editingContact}
    onClose={() => (isModalOpen = false)}
    onSave={handleSaveContact}
/>

<style>
    .contacts-page {
        display: grid;
        grid-template-columns: 320px 1fr;
        height: 100%;
        gap: 1px;
        background: #27272a;
    }

    .contacts-page.mobile {
        display: block;
    }

    .contact-list-panel.hidden,
    .contact-detail-panel.hidden {
        display: none;
    }

    .back-btn {
        position: absolute;
        top: 1rem;
        left: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        background: transparent;
        border: none;
        color: #fff;
        font-weight: 500;
        cursor: pointer;
        z-index: 10;
        padding: 0.5rem;
    }

    /* Left Panel */
    .contact-list-panel {
        background: #09090b;
        display: flex;
        flex-direction: column;
        height: 100%;
        overflow: hidden;
    }

    .list-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 1rem 1rem 0.75rem;
        border-bottom: 1px solid #27272a;
    }

    .list-header h2 {
        font-size: 1.125rem;
        font-weight: 600;
        color: #fff;
        margin: 0;
    }

    .add-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 32px;
        height: 32px;
        border-radius: 8px;
        background: #3b82f6;
        border: none;
        color: #fff;
        cursor: pointer;
        transition: all 0.15s;
    }

    .add-btn:hover {
        background: #2563eb;
    }

    .search-box {
        display: flex;
        align-items: center;
        gap: 8px;
        margin: 0.75rem;
        padding: 0.5rem 0.75rem;
        background: #000;
        border: 1px solid #27272a;
        border-radius: 8px;
    }

    .search-box svg {
        color: #52525b;
        flex-shrink: 0;
    }

    .search-box input {
        flex: 1;
        background: transparent;
        border: none;
        color: #fff;
        font-size: 0.875rem;
        outline: none;
    }

    .search-box input::placeholder {
        color: #52525b;
    }

    .contact-list {
        flex: 1;
        overflow-y: auto;
        padding-bottom: 1rem;
    }

    .letter-group {
        margin-bottom: 0.5rem;
    }

    .letter-header {
        padding: 0.5rem 1rem;
        font-size: 0.75rem;
        font-weight: 600;
        color: #3b82f6;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        position: sticky;
        top: 0;
        background: #09090b;
    }

    .contact-item {
        display: flex;
        align-items: center;
        gap: 12px;
        width: 100%;
        padding: 0.625rem 1rem;
        background: transparent;
        border: none;
        text-align: left;
        cursor: pointer;
        transition: background 0.15s;
    }

    .contact-item:hover {
        background: #18181b;
    }

    .contact-item.selected {
        background: #1e293b;
    }

    .avatar {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.875rem;
        font-weight: 600;
        color: #fff;
        flex-shrink: 0;
    }

    .contact-info {
        flex: 1;
        min-width: 0;
    }

    .contact-info .name {
        display: block;
        font-size: 0.875rem;
        font-weight: 500;
        color: #fff;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .contact-info .detail {
        display: block;
        font-size: 0.75rem;
        color: #71717a;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    /* Right Panel */
    .contact-detail-panel {
        background: #000;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 2rem;
    }

    .detail-card {
        width: 100%;
        max-width: 500px;
    }

    .detail-header {
        text-align: center;
        margin-bottom: 2rem;
    }

    .large-avatar {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2rem;
        font-weight: 600;
        color: #fff;
        margin: 0 auto 1rem;
    }

    .detail-header h1 {
        font-size: 1.5rem;
        font-weight: 600;
        color: #fff;
        margin: 0;
    }

    .detail-header .org {
        font-size: 0.875rem;
        color: #71717a;
        margin: 0.25rem 0 0;
    }

    .detail-sections {
        background: #09090b;
        border: 1px solid #27272a;
        border-radius: 12px;
        overflow: hidden;
    }

    .detail-row {
        display: flex;
        align-items: flex-start;
        gap: 1rem;
        padding: 1rem;
        border-bottom: 1px solid #27272a;
    }

    .detail-row:last-child {
        border-bottom: none;
    }

    .row-icon {
        width: 36px;
        height: 36px;
        border-radius: 8px;
        background: #18181b;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #71717a;
        flex-shrink: 0;
    }

    .row-content {
        flex: 1;
    }

    .row-content .label {
        display: block;
        font-size: 0.75rem;
        color: #71717a;
        margin-bottom: 0.25rem;
    }

    .row-content .value {
        display: block;
        font-size: 0.9375rem;
        color: #fff;
        text-decoration: none;
    }

    .row-content a.value:hover {
        color: #3b82f6;
    }

    .notes-text {
        margin: 0;
        white-space: pre-wrap;
        line-height: 1.5;
    }

    .detail-actions {
        display: flex;
        gap: 0.75rem;
        justify-content: center;
        margin-top: 1.5rem;
    }

    .edit-btn,
    .delete-btn {
        display: flex;
        align-items: center;
        gap: 6px;
        padding: 0.625rem 1rem;
        border-radius: 8px;
        font-size: 0.875rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.15s;
    }

    .edit-btn {
        background: #fff;
        border: none;
        color: #000;
    }

    .edit-btn:hover {
        background: #e5e5e5;
    }

    .delete-btn {
        background: transparent;
        border: 1px solid #27272a;
        color: #ef4444;
    }

    .delete-btn:hover {
        background: rgba(239, 68, 68, 0.1);
        border-color: #ef4444;
    }

    /* Empty States */
    .empty-detail {
        text-align: center;
        color: #52525b;
    }

    .empty-detail svg {
        margin-bottom: 1rem;
    }

    .empty-detail h3 {
        font-size: 1.125rem;
        font-weight: 500;
        color: #a1a1aa;
        margin: 0 0 0.5rem;
    }

    .empty-detail p {
        font-size: 0.875rem;
        margin: 0;
    }

    .empty-state {
        text-align: center;
        padding: 3rem 1rem;
        color: #52525b;
    }

    .empty-state svg {
        margin-bottom: 1rem;
    }

    .empty-state p {
        margin: 0 0 1rem;
        color: #71717a;
    }

    .empty-state button {
        padding: 0.5rem 1rem;
        background: #3b82f6;
        border: none;
        border-radius: 6px;
        color: #fff;
        font-size: 0.875rem;
        cursor: pointer;
    }

    .empty-state button:hover {
        background: #2563eb;
    }

    .loading-state {
        padding: 1rem;
    }

    .skeleton-item {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 0.625rem 0;
    }

    .skeleton-text {
        flex: 1;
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

    .w-10 {
        width: 40px;
    }
    .h-10 {
        height: 40px;
    }
    .h-4 {
        height: 16px;
    }
    .h-3 {
        height: 12px;
    }
    .w-24 {
        width: 96px;
    }
    .w-32 {
        width: 128px;
    }
    .mt-1 {
        margin-top: 4px;
    }
    .rounded-full {
        border-radius: 50%;
    }
</style>
