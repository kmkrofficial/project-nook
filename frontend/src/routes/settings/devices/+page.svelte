<script lang="ts">
    import { api, type AppToken } from "$lib/api";
    import { onMount } from "svelte";
    import QRCode from "qrcode";
    import { fade } from "svelte/transition";
    import { toast } from "$lib/toast.svelte";
    import { userState } from "$lib/state/user.svelte";

    let tokens = $state<AppToken[]>([]);
    let loading = $state(true);
    let showModal = $state(false);

    // New Token State
    let newTokenName = $state("");
    let currentToken = $state<AppToken | null>(null);
    let qrCodeUrl = $state("");
    let activeTab = $state<"android" | "ios" | "other">("android");

    onMount(async () => {
        await loadTokens();
    });

    async function loadTokens() {
        loading = true;
        try {
            tokens = await api.get<AppToken[]>("/tokens");
        } catch (e) {
            console.error("Failed to load tokens", e);
            toast.error("Failed to load devices");
        } finally {
            loading = false;
        }
    }

    async function generateToken() {
        if (!newTokenName.trim()) {
            toast.error("Please enter a device name");
            return;
        }

        try {
            const res = await api.post<AppToken>("/tokens", {
                description: newTokenName,
            });
            currentToken = res;

            // Generate Configuration
            await generateQRCode(res);

            showModal = true;
            newTokenName = "";
            loadTokens();
        } catch (e) {
            console.error(e);
            toast.error("Failed to generate token");
        }
    }

    async function revokeToken(id: number) {
        if (
            !confirm("Are you sure? This device will stop syncing immediately.")
        )
            return;
        try {
            await api.del(`/tokens/${id}`);
            toast.success("Device revoked");
            loadTokens();
        } catch (e) {
            toast.error("Failed to revoke token");
        }
    }

    async function generateQRCode(token: AppToken) {
        if (!token.token) return;

        // DAVx5 URL Scheme Format: davx5://user:password@host/path
        // When scanned, DAVx5 rewrites davx5:// to https:// and populates credentials
        // Reference: https://www.davx5.com/tested-with/davx5#uri-schemes

        const host = window.location.host;
        const email = userState.current?.email || "";
        const userId = userState.current?.id || "";
        const path = `/api/v1/dav/${userId}`;

        // Encode credentials for URL (user:password format)
        const encodedEmail = encodeURIComponent(email);
        const encodedToken = encodeURIComponent(token.token);

        // Final format: davx5://email:token@host/path
        const configUrl = `davx5://${encodedEmail}:${encodedToken}@${host}${path}`;

        try {
            qrCodeUrl = await QRCode.toDataURL(configUrl);
        } catch (err) {
            console.error(err);
        }
    }

    function copyToken() {
        if (currentToken?.token) {
            navigator.clipboard.writeText(currentToken.token);
            toast.success("Copied to clipboard");
        }
    }
</script>

<div class="max-w-4xl mx-auto space-y-8">
    <div>
        <h1 class="text-3xl font-bold text-white mb-2">Connect a Client</h1>
        <p class="text-muted">
            Generate secure passwords for your calendar and contact apps.
        </p>
    </div>

    <!-- Generator Section -->
    <div class="bg-surface border border-border rounded-xl p-6">
        <h2 class="text-lg font-semibold text-white mb-4">Add New Device</h2>

        <!-- Tabs -->
        <div class="flex gap-4 border-b border-white/10 mb-6">
            <button
                class="pb-2 text-sm font-medium transition-colors {activeTab ===
                'android'
                    ? 'text-accent border-b-2 border-accent'
                    : 'text-muted hover:text-white'}"
                onclick={() => (activeTab = "android")}
            >
                Android (DAVx5)
            </button>
            <button
                class="pb-2 text-sm font-medium transition-colors {activeTab ===
                'ios'
                    ? 'text-accent border-b-2 border-accent'
                    : 'text-muted hover:text-white'}"
                onclick={() => (activeTab = "ios")}
            >
                iOS / macOS
            </button>
            <button
                class="pb-2 text-sm font-medium transition-colors {activeTab ===
                'other'
                    ? 'text-accent border-b-2 border-accent'
                    : 'text-muted hover:text-white'}"
                onclick={() => (activeTab = "other")}
            >
                Other
            </button>
        </div>

        <div class="flex gap-4 items-end">
            <div class="flex-1">
                <label
                    for="deviceName"
                    class="block text-sm font-medium text-muted mb-1"
                    >Device Name</label
                >
                <input
                    id="deviceName"
                    type="text"
                    bind:value={newTokenName}
                    placeholder={activeTab === "android"
                        ? "e.g. My Pixel 7"
                        : activeTab === "ios"
                          ? "e.g. Personal iPhone"
                          : "e.g. Thunderbird"}
                    class="w-full bg-background border border-border rounded-lg px-4 py-2 text-white focus:outline-none focus:border-accent"
                />
            </div>
            <button
                onclick={generateToken}
                class="bg-accent hover:bg-accent/90 text-white px-6 py-2 rounded-lg font-medium transition-colors h-[42px]"
            >
                Generate Sync Key
            </button>
        </div>

        <p class="text-sm text-muted mt-3">
            {#if activeTab === "android"}
                Recommended for Android. Use with <strong>DAVx5</strong> app.
            {:else if activeTab === "ios"}
                Works with native <strong
                    >Settings &gt; Mail &gt; Accounts &gt; Add Account</strong
                >.
            {:else}
                Generic CalDAV/CardDAV clients.
            {/if}
        </p>
    </div>

    <!-- List Section -->
    <div>
        <h2 class="text-lg font-semibold text-white mb-4">Active Devices</h2>
        {#if loading}
            <div class="flex justify-center py-8">
                <div
                    class="animate-spin rounded-full h-8 w-8 border-b-2 border-accent"
                ></div>
            </div>
        {:else if tokens.length === 0}
            <div
                class="text-center py-8 bg-surface border border-border rounded-xl"
            >
                <p class="text-muted">No devices connected yet.</p>
            </div>
        {:else}
            <div
                class="bg-surface border border-border rounded-xl overflow-hidden"
            >
                <table class="w-full text-left">
                    <thead class="bg-white/5 text-xs uppercase text-muted">
                        <tr>
                            <th class="px-6 py-4 font-medium">Name</th>
                            <th class="px-6 py-4 font-medium">Created</th>
                            <th class="px-6 py-4 font-medium">Last Used</th>
                            <th class="px-6 py-4 text-right">Action</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-border">
                        {#each tokens as token (token.id)}
                            <tr class="hover:bg-white/5 transition-colors">
                                <td class="px-6 py-4 text-white font-medium"
                                    >{token.description}</td
                                >
                                <td class="px-6 py-4 text-muted text-sm"
                                    >{new Date(
                                        token.created_at,
                                    ).toLocaleDateString()}</td
                                >
                                <td class="px-6 py-4 text-muted text-sm">
                                    {token.last_used_at
                                        ? new Date(
                                              token.last_used_at,
                                          ).toLocaleDateString()
                                        : "Never"}
                                </td>
                                <td class="px-6 py-4 text-right">
                                    <button
                                        onclick={() => revokeToken(token.id)}
                                        class="text-red-400 hover:text-red-300 text-sm hover:underline"
                                    >
                                        Revoke
                                    </button>
                                </td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>
        {/if}
    </div>
</div>

<!-- Success Modal -->
{#if showModal && currentToken}
    <div
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm"
        transition:fade={{ duration: 150 }}
    >
        <div
            class="bg-surface border border-border rounded-xl shadow-2xl w-full max-w-lg overflow-hidden"
        >
            <div class="p-6 border-b border-border">
                <h2 class="text-xl font-bold text-white">
                    Setup {currentToken.description}
                </h2>
                <p class="text-muted text-sm mt-1">
                    Use these credentials to sign in. This key will <strong
                        >not</strong
                    > be shown again.
                </p>
            </div>

            <div class="p-6 space-y-6">
                <!-- QR Code for Android -->
                {#if activeTab === "android" && qrCodeUrl}
                    <div
                        class="flex flex-col items-center gap-4 bg-white/5 p-4 rounded-lg"
                    >
                        <img
                            src={qrCodeUrl}
                            alt="DAVx5 Configuration QR"
                            class="w-48 h-48 rounded bg-white p-2"
                        />
                        <p class="text-sm text-center text-muted">
                            Open <strong>DAVx5</strong> on your phone,<br
                            />select "Login with QR Code", and scan this.
                        </p>
                    </div>
                {/if}

                <!-- Manual Config -->
                <div class="space-y-4">
                    <div>
                        <div
                            class="block text-xs font-medium text-muted uppercase mb-1"
                        >
                            Server URL
                        </div>
                        <div
                            class="bg-black/30 border border-white/10 rounded px-3 py-2 text-sm text-white font-mono break-all select-all"
                        >
                            {window.location.origin}/api/v1/dav/{userState
                                .current?.id}
                        </div>
                    </div>

                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <div
                                class="block text-xs font-medium text-muted uppercase mb-1"
                            >
                                Username
                            </div>
                            <div
                                class="bg-black/30 border border-white/10 rounded px-3 py-2 text-sm text-white font-mono select-all"
                            >
                                {userState.current?.email}
                            </div>
                        </div>
                        <div>
                            <div
                                class="block text-xs font-medium text-muted uppercase mb-1"
                            >
                                Password (Sync Key)
                            </div>
                            <button
                                onclick={copyToken}
                                class="w-full text-left group relative"
                            >
                                <div
                                    class="bg-accent/20 border border-accent/50 rounded px-3 py-2 text-sm text-accent font-mono font-bold break-all"
                                >
                                    {currentToken.token}
                                </div>
                                <span
                                    class="absolute right-2 top-2 text-xs text-accent opacity-0 group-hover:opacity-100 transition-opacity"
                                    >Copy</span
                                >
                            </button>
                        </div>
                    </div>
                </div>

                <div
                    class="bg-yellow-500/10 border border-yellow-500/20 rounded p-3"
                >
                    <p class="text-xs text-yellow-200">
                        <strong>Important:</strong> Do not use your main login password.
                        Use the Sync Key above.
                    </p>
                </div>
            </div>

            <div class="p-4 bg-white/5 flex justify-end">
                <button
                    onclick={() => (showModal = false)}
                    class="bg-white text-black hover:bg-white/90 px-6 py-2 rounded-lg font-bold transition-colors"
                >
                    Done
                </button>
            </div>
        </div>
    </div>
{/if}
