<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { goto } from "$app/navigation";
    import { toast } from "$lib/toast.svelte";

    let email = $state("");
    let password = $state("");
    let loading = $state(false);
    let formShake = $state(false);
    let checkingAuth = $state(true);

    onMount(async () => {
        // Check if already authenticated
        try {
            await api.get("/users/me");
            // Already logged in, redirect to dashboard
            goto("/dashboard", { replaceState: true });
        } catch (e) {
            // Not authenticated, show login form
            checkingAuth = false;
        }
    });
    async function handleSubmit() {
        if (loading) return;
        loading = true;

        try {
            await api.post("/auth/token", { email, password });
            goto("/dashboard");
        } catch (e: any) {
            console.error(e);
            // Trigger shake animation
            formShake = true;
            setTimeout(() => (formShake = false), 500);

            // Show error toast
            toast.error("Credentials invalid");
        } finally {
            loading = false;
        }
    }

    function handleGithubLogin() {
        window.location.href = "/api/v1/auth/login/github";
    }
</script>

<div class="min-h-screen flex items-center justify-center bg-background px-4">
    {#if checkingAuth}
        <!-- Skeleton loader while checking auth -->
        <div class="max-w-md w-full space-y-6">
            <div class="skeleton h-10 w-48 mx-auto"></div>
            <div class="skeleton h-4 w-32 mx-auto"></div>
            <div class="space-y-4">
                <div class="skeleton h-10 w-full"></div>
                <div class="skeleton h-10 w-full"></div>
                <div class="skeleton h-12 w-full"></div>
            </div>
        </div>
    {:else}
        <div
            class="max-w-md w-full bg-surface border border-border rounded-xl p-8 shadow-2xl animate-fade-in {formShake
                ? 'animate-shake'
                : ''}"
        >
            <div class="text-center mb-8">
                <h1 class="text-3xl font-bold text-white tracking-tight mb-2">
                    Project Nook
                </h1>
                <p class="text-muted">Sign in to your vault</p>
            </div>

            <form
                class="space-y-4"
                onsubmit={(e) => {
                    e.preventDefault();
                    handleSubmit();
                }}
            >
                <div>
                    <label
                        for="email"
                        class="block text-sm font-medium text-muted mb-1"
                        >Email</label
                    >
                    <input
                        id="email"
                        type="email"
                        bind:value={email}
                        required
                        class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent transition-colors"
                        placeholder="you@example.com"
                        autocomplete="email"
                    />
                </div>
                <div>
                    <label
                        for="password"
                        class="block text-sm font-medium text-muted mb-1"
                        >Password</label
                    >
                    <input
                        id="password"
                        type="password"
                        bind:value={password}
                        required
                        class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent transition-colors"
                        placeholder="••••••••"
                        autocomplete="current-password"
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    class="w-full bg-white text-black font-bold py-2 rounded hover:bg-gray-200 transition-colors disabled:opacity-50"
                >
                    {loading ? "Signing in..." : "Sign in"}
                </button>
            </form>

            <div class="relative flex items-center justify-center my-6">
                <span class="absolute bg-surface px-2 text-muted text-xs"
                    >OR</span
                >
                <div class="w-full border-t border-border"></div>
            </div>

            <button
                onclick={handleGithubLogin}
                class="w-full bg-[#24292e] text-white border border-border font-medium py-2 rounded flex items-center justify-center gap-2 hover:bg-[#2f363d] transition-colors"
            >
                <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                    <path
                        d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"
                    />
                </svg>
                Sign in with GitHub
            </button>
        </div>
    {/if}
</div>
