<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { goto } from "$app/navigation";

    let checking = $state(true);
    let error = $state("");

    onMount(async () => {
        try {
            // Check system status
            const status = await api.get<{ initialized: boolean }>(
                "/system/status",
            );

            if (!status.initialized) {
                // First run - go to setup
                goto("/setup", { replaceState: true });
                return;
            }

            // System is initialized, check if user is logged in
            try {
                await api.get("/users/me");
                // User is authenticated, go to dashboard
                goto("/dashboard", { replaceState: true });
            } catch (authError) {
                // Not authenticated, go to login
                goto("/login", { replaceState: true });
            }
        } catch (e: any) {
            console.error("Failed to check system status", e);
            error =
                "Could not connect to server. Please ensure the backend is running.";
            checking = false;
        }
    });
</script>

<div class="min-h-screen flex items-center justify-center bg-background">
    {#if error}
        <div
            class="max-w-md w-full bg-surface border border-border rounded-xl p-8 text-center"
        >
            <div class="text-red-400 mb-4">
                <svg
                    class="w-12 h-12 mx-auto"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                >
                    <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                    />
                </svg>
            </div>
            <h2 class="text-xl font-bold text-white mb-2">Connection Error</h2>
            <p class="text-muted text-sm">{error}</p>
            <button
                onclick={() => window.location.reload()}
                class="mt-4 px-4 py-2 bg-white text-black rounded font-medium hover:bg-gray-200 transition-colors"
            >
                Retry
            </button>
        </div>
    {:else}
        <!-- Skeleton loader while checking -->
        <div class="space-y-4 text-center">
            <div class="skeleton h-8 w-32 mx-auto rounded-full"></div>
            <div class="skeleton h-4 w-48 mx-auto"></div>
        </div>
    {/if}
</div>
