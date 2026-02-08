<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { goto } from "$app/navigation";
    import PasswordStrengthMeter from "$lib/components/PasswordStrengthMeter.svelte";
    import { toast } from "$lib/toast.svelte";

    let email = $state("");
    let password = $state("");
    let confirmPassword = $state("");
    let submitting = $state(false);
    let checkingStatus = $state(true);

    onMount(async () => {
        // Verify system is not already initialized
        try {
            const status = await api.get<{ initialized: boolean }>(
                "/system/status",
            );
            if (status.initialized) {
                // Already set up, redirect to login
                goto("/login");
            }
        } catch (e) {
            console.error("Failed to check system status", e);
            toast.error("Could not connect to server");
        } finally {
            checkingStatus = false;
        }
    });

    async function handleSetup() {
        if (submitting) return;

        // Validation
        if (!email || !password) {
            toast.error("Email and password are required");
            return;
        }

        if (password !== confirmPassword) {
            toast.error("Passwords do not match");
            return;
        }

        if (password.length < 8) {
            toast.error("Password must be at least 8 characters");
            return;
        }

        submitting = true;

        try {
            const result = await api.post<{ access_token: string }>(
                "/system/setup",
                {
                    email,
                    password,
                },
            );

            toast.success("System initialized! Welcome to Nook.");

            // The cookie is set by the backend, so we can navigate directly
            goto("/dashboard");
        } catch (e: any) {
            console.error(e);
            toast.error(e.message || "Setup failed");
        } finally {
            submitting = false;
        }
    }
</script>

<div class="min-h-screen flex items-center justify-center bg-background px-4">
    {#if checkingStatus}
        <!-- Skeleton Loader -->
        <div class="max-w-md w-full space-y-6">
            <div class="skeleton h-10 w-48 mx-auto"></div>
            <div class="skeleton h-4 w-64 mx-auto"></div>
            <div class="space-y-4">
                <div class="skeleton h-10 w-full"></div>
                <div class="skeleton h-10 w-full"></div>
                <div class="skeleton h-10 w-full"></div>
                <div class="skeleton h-12 w-full"></div>
            </div>
        </div>
    {:else}
        <div
            class="max-w-md w-full bg-surface border border-border rounded-xl p-8 shadow-2xl animate-fade-in"
        >
            <div class="text-center mb-8">
                <h1 class="text-3xl font-bold text-white tracking-tight mb-2">
                    Initialize Nook.
                </h1>
                <p class="text-muted">
                    Create the Owner account to claim this server.
                </p>
            </div>

            <form
                class="space-y-4"
                onsubmit={(e) => {
                    e.preventDefault();
                    handleSetup();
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
                        placeholder="admin@example.com"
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
                        autocomplete="new-password"
                    />
                    <PasswordStrengthMeter {password} />
                </div>

                <div>
                    <label
                        for="confirmPassword"
                        class="block text-sm font-medium text-muted mb-1"
                        >Confirm Password</label
                    >
                    <input
                        id="confirmPassword"
                        type="password"
                        bind:value={confirmPassword}
                        required
                        class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent transition-colors"
                        placeholder="••••••••"
                        autocomplete="new-password"
                    />
                </div>

                <button
                    type="submit"
                    disabled={submitting}
                    class="w-full bg-white text-black font-bold py-3 rounded hover:bg-gray-200 transition-colors disabled:opacity-50 mt-6"
                >
                    {submitting ? "Initializing..." : "Initialize Nook"}
                </button>
            </form>

            <p class="text-center text-xs text-muted mt-6">
                This account will have full administrative access.
            </p>
        </div>
    {/if}
</div>
