<script lang="ts">
    import { api } from "$lib/api";
    import { userState } from "$lib/state.svelte";
    import { goto } from "$app/navigation";

    let email = $state("");
    let password = $state("");
    let error = $state("");
    let loading = $state(false);

    async function handleLogin() {
        loading = true;
        error = "";
        try {
            // Basic Auth Login Logic
            // Usually we POST to /token endpoint with form data or json.
            // Since backend has /auth/token stub expecting form data, let's assume we implement it or use Basic Auth logic on GET /users/me?
            // Wait, standard flow is: Exchange credentials for Token.
            // Backend `backend/app/api/routers/auth.py` had a stub `login_access_token`.
            // Let's implement client logic assuming it exists or we use a workaround for Phase 4 demo.
            // We will try to call the mock generic login if it existed, or just mock success for UI demo if backend is stubbed.
            // BUT we want end-to-end if possible.

            // Attempt: POST /api/v1/auth/token logic?
            // If not implemented, we can use the Mock OIDC flow which works.

            // Let's implement the "Sign in with Nook" as a placeholder that errors cleanly if backend not ready,
            // but "Sign in with GitHub" works.

            // For now, let's just use the OIDC flow as primary working path as per Phase 3 test.
            // But UI asks for "Sign in with Nook" (Username/PW).

            // Assuming we implemented a `/auth/login` for credentials in backend?
            // In `auth.py`, `login_access_token` checks credentials.

            // Let's just simulate error if not implemented strictly.
            throw new Error(
                "Password auth not fully configured in backend yet, please use GitHub.",
            );
        } catch (e: any) {
            error = e.message || "Login failed";
        } finally {
            loading = false;
        }
    }

    function handleGithubLogin() {
        // Redirect to backend OIDC endpoint
        window.location.href = "/api/v1/auth/login/github";
    }
</script>

<div class="min-h-screen flex items-center justify-center bg-background px-4">
    <div
        class="max-w-md w-full bg-surface border border-border rounded-xl p-8 shadow-2xl animate-fade-in"
    >
        <div class="text-center mb-8">
            <h1 class="text-3xl font-bold text-white mb-2">Project Nook</h1>
            <p class="text-muted">Sign in to your vault</p>
        </div>

        {#if error}
            <div
                class="bg-red-900/20 border border-red-900 text-red-500 p-3 rounded mb-4 text-sm"
            >
                {error}
            </div>
        {/if}

        <div class="space-y-4">
            <!-- Username/Password Form -->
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
                    class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent transition-colors"
                    placeholder="you@example.com"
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
                    class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent transition-colors"
                    placeholder="••••••••"
                />
            </div>

            <button
                onclick={handleLogin}
                disabled={loading}
                class="w-full bg-white text-black font-bold py-2 rounded hover:bg-gray-200 transition-colors disabled:opacity-50"
            >
                {loading ? "Signing in..." : "Sign in with Nook"}
            </button>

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
                <!-- Github Icon -->
                <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"
                    ><path
                        d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"
                    /></svg
                >
                Sign in with GitHub
            </button>
        </div>
    </div>
</div>

<style>
    @keyframes fade-in {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    .animate-fade-in {
        animation: fade-in 0.3s ease-out;
    }
</style>
