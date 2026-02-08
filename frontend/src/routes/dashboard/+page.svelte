<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { userState } from "$lib/state/user.svelte";

    interface StorageMetrics {
        used_bytes: number;
        total_bytes: number;
        used_formatted: string;
        total_formatted: string;
    }

    interface UpcomingEvent {
        uid: string;
        title: string;
        start: string;
    }

    interface SystemMetrics {
        health: string;
        storage: StorageMetrics;
        upcoming_events: UpcomingEvent[];
        active_sessions: number;
        user_count?: number;
    }

    let metrics = $state<SystemMetrics | null>(null);
    let loading = $state(true);
    let error = $state("");

    onMount(async () => {
        try {
            metrics = await api.get<SystemMetrics>("/system/metrics");
        } catch (e: any) {
            console.error("Failed to load metrics", e);
            error = "Failed to load dashboard metrics";
        } finally {
            loading = false;
        }
    });

    function formatEventDate(isoString: string): string {
        try {
            const date = new Date(isoString);
            return date.toLocaleDateString("en-US", {
                weekday: "short",
                month: "short",
                day: "numeric",
                hour: "numeric",
                minute: "2-digit",
            });
        } catch {
            return isoString;
        }
    }

    function getStoragePercent(): number {
        if (!metrics) return 0;
        return (metrics.storage.used_bytes / metrics.storage.total_bytes) * 100;
    }
</script>

<div class="space-y-6">
    <div>
        <h1 class="text-3xl font-bold text-white tracking-tight">Dashboard</h1>
        <p class="text-muted">
            Welcome back{userState.current?.email
                ? `, ${userState.current.email}`
                : ""}.
        </p>
    </div>

    {#if loading}
        <!-- Skeleton Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {#each [1, 2, 3, 4] as _}
                <div class="bg-surface border border-border rounded-xl p-6">
                    <div class="skeleton h-6 w-32 mb-4"></div>
                    <div class="skeleton h-8 w-24 mb-2"></div>
                    <div class="skeleton h-4 w-40"></div>
                </div>
            {/each}
        </div>
    {:else if error}
        <div
            class="bg-red-900/20 border border-red-900 text-red-400 p-4 rounded-lg"
        >
            {error}
        </div>
    {:else if metrics}
        <!-- Metrics Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <!-- The Pulse: System Health -->
            <div class="bg-surface border border-border rounded-xl p-6">
                <div class="flex items-center gap-3 mb-4">
                    <div class="relative">
                        <div
                            class="w-3 h-3 rounded-full {metrics.health ===
                            'operational'
                                ? 'bg-green-500'
                                : metrics.health === 'degraded'
                                  ? 'bg-yellow-500'
                                  : 'bg-red-500'}"
                        ></div>
                        {#if metrics.health === "operational"}
                            <div
                                class="absolute inset-0 w-3 h-3 bg-green-500 rounded-full animate-ping opacity-75"
                            ></div>
                        {/if}
                    </div>
                    <h2 class="text-lg font-semibold text-white">The Pulse</h2>
                </div>
                <p
                    class="{metrics.health === 'operational'
                        ? 'text-green-400'
                        : metrics.health === 'degraded'
                          ? 'text-yellow-400'
                          : 'text-red-400'} font-medium text-xl capitalize"
                >
                    {metrics.health}
                </p>
                <p class="text-muted text-sm mt-1">All systems running</p>
            </div>

            <!-- The Vault: Storage -->
            <div class="bg-surface border border-border rounded-xl p-6">
                <h2 class="text-lg font-semibold text-white mb-4">The Vault</h2>
                <div class="flex items-baseline gap-2 mb-3">
                    <span class="text-2xl font-bold text-white"
                        >{metrics.storage.used_formatted}</span
                    >
                    <span class="text-muted text-sm"
                        >/ {metrics.storage.total_formatted}</span
                    >
                </div>
                <div class="h-2 bg-border rounded-full overflow-hidden">
                    <div
                        class="h-full bg-accent transition-all duration-500"
                        style="width: {Math.min(getStoragePercent(), 100)}%"
                    ></div>
                </div>
                <p class="text-muted text-xs mt-2">
                    {getStoragePercent().toFixed(1)}% used
                </p>
            </div>

            <!-- Upcoming Events -->
            <div class="bg-surface border border-border rounded-xl p-6">
                <h2 class="text-lg font-semibold text-white mb-4">Upcoming</h2>
                {#if metrics.upcoming_events.length > 0}
                    <div class="space-y-3">
                        {#each metrics.upcoming_events as event}
                            <a href="/calendar" class="block group">
                                <p
                                    class="text-white text-sm font-medium group-hover:text-accent transition-colors truncate"
                                >
                                    {event.title}
                                </p>
                                <p class="text-muted text-xs">
                                    {formatEventDate(event.start)}
                                </p>
                            </a>
                        {/each}
                    </div>
                {:else}
                    <p class="text-muted text-sm">No upcoming events</p>
                {/if}
                <a
                    href="/calendar"
                    class="text-accent text-sm hover:underline mt-4 inline-block"
                >
                    View Calendar →
                </a>
            </div>

            <!-- Sync Status -->
            <div class="bg-surface border border-border rounded-xl p-6">
                <h2 class="text-lg font-semibold text-white mb-4">
                    Sync Status
                </h2>
                <div class="flex items-baseline gap-2">
                    <span class="text-3xl font-bold text-white"
                        >{metrics.active_sessions}</span
                    >
                    <span class="text-muted"
                        >Active {metrics.active_sessions === 1
                            ? "Session"
                            : "Sessions"}</span
                    >
                </div>
                <div class="mt-4 flex items-center gap-2 text-green-400">
                    <svg
                        class="w-4 h-4"
                        fill="currentColor"
                        viewBox="0 0 20 20"
                    >
                        <path
                            fill-rule="evenodd"
                            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                            clip-rule="evenodd"
                        />
                    </svg>
                    <span class="text-sm">Synced</span>
                </div>
            </div>
        </div>

        <!-- Quick Actions -->
        <div class="bg-surface border border-border rounded-xl p-6">
            <h2 class="text-lg font-semibold text-white mb-4">Quick Actions</h2>
            <div class="flex flex-wrap gap-3">
                <a
                    href="/calendar"
                    class="px-4 py-2 bg-background border border-border rounded-lg text-white hover:border-accent transition-colors flex items-center gap-2"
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
                            d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
                        />
                    </svg>
                    Calendar
                </a>
                <a
                    href="/settings"
                    class="px-4 py-2 bg-background border border-border rounded-lg text-white hover:border-accent transition-colors flex items-center gap-2"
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
                            d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
                        />
                        <path
                            stroke-linecap="round"
                            stroke-linejoin="round"
                            stroke-width="2"
                            d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                        />
                    </svg>
                    Settings
                </a>

                {#if userState.current?.is_superuser && metrics?.user_count !== undefined}
                    <a
                        href="/admin/users"
                        class="px-4 py-2 bg-background border border-border rounded-lg text-white hover:border-accent transition-colors flex items-center gap-2"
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
                                d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z"
                            />
                        </svg>
                        Admin Users ({metrics.user_count})
                    </a>
                {/if}
            </div>
        </div>
    {/if}
</div>
