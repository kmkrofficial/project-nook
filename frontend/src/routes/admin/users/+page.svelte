<script lang="ts">
    import { api, type User } from "$lib/api";
    import { userState } from "$lib/state/user.svelte";
    import { onMount } from "svelte";
    import { fade } from "svelte/transition";
    import { toast } from "$lib/toast.svelte";

    let users = $state<User[]>([]);
    let loading = $state(true);
    let showModal = $state(false);
    let editingUser = $state<User | null>(null);

    // Form State
    let formEmail = $state("");
    let formPassword = $state("");
    let formIsActive = $state(true);
    let formIsSuperuser = $state(false);

    async function loadUsers() {
        loading = true;
        try {
            users = await api.get<User[]>("/users");
        } catch (e) {
            console.error("Failed to load users", e);
            toast.error("Failed to load users");
        } finally {
            loading = false;
        }
    }

    onMount(() => {
        if (userState.current?.is_superuser) {
            loadUsers();
        }
    });

    function openCreateModal() {
        editingUser = null;
        formEmail = "";
        formPassword = "";
        formIsActive = true;
        formIsSuperuser = false;
        showModal = true;
    }

    function openEditModal(user: User) {
        editingUser = user;
        formEmail = user.email;
        formPassword = ""; // Don't show password
        formIsActive = user.is_active;
        formIsSuperuser = user.is_superuser || false;
        showModal = true;
    }

    async function handleSubmit() {
        try {
            if (editingUser) {
                // Update
                const payload: any = {
                    email: formEmail,
                    is_active: formIsActive,
                    is_superuser: formIsSuperuser,
                };
                if (formPassword) payload.password = formPassword;

                await api.patch(`/users/${editingUser.id}`, payload);
                toast.success("User updated");
            } else {
                // Create
                if (!formPassword) {
                    toast.error("Password is required for new users");
                    return;
                }
                await api.post("/users", {
                    email: formEmail,
                    password: formPassword,
                    is_active: formIsActive,
                    is_superuser: formIsSuperuser,
                });
                toast.success("User created");
            }
            showModal = false;
            loadUsers();
        } catch (e: any) {
            toast.error(e.message || "Operation failed");
        }
    }

    async function deleteUser(user: User) {
        if (!confirm(`Are you sure you want to delete ${user.email}?`)) return;
        try {
            await api.del(`/users/${user.id}`);
            toast.success("User deleted");
            loadUsers();
        } catch (e: any) {
            toast.error(e.message || "Failed to delete user");
        }
    }
</script>

<div class="space-y-6">
    <div class="flex items-center justify-between">
        <div>
            <h1 class="text-2xl font-bold text-white">User Management</h1>
            <p class="text-muted text-sm">
                Manage system access and permissions
            </p>
        </div>
        <button
            onclick={openCreateModal}
            class="bg-accent hover:bg-accent/90 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2"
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
                    d="M12 4v16m8-8H4"
                />
            </svg>
            Add User
        </button>
    </div>

    {#if loading}
        <div class="flex justify-center py-12">
            <div
                class="animate-spin rounded-full h-8 w-8 border-b-2 border-accent"
            ></div>
        </div>
    {:else}
        <div class="bg-surface rounded-lg border border-border overflow-hidden">
            <table class="w-full text-left">
                <thead>
                    <tr
                        class="bg-white/5 border-b border-border text-sm text-muted uppercase tracking-wider"
                    >
                        <th class="px-6 py-4 font-medium">Email</th>
                        <th class="px-6 py-4 font-medium">Role</th>
                        <th class="px-6 py-4 font-medium">Status</th>
                        <th class="px-6 py-4 font-medium text-right">Actions</th
                        >
                    </tr>
                </thead>
                <tbody class="divide-y divide-border">
                    {#each users as user (user.id)}
                        <tr class="hover:bg-white/5 transition-colors">
                            <td class="px-6 py-4 text-white">
                                <div class="flex items-center gap-3">
                                    <div
                                        class="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center text-xs font-bold"
                                    >
                                        {user.email[0].toUpperCase()}
                                    </div>
                                    {user.email}
                                </div>
                            </td>
                            <td class="px-6 py-4 text-muted">
                                {#if user.is_superuser}
                                    <span
                                        class="bg-indigo-500/20 text-indigo-300 px-2 py-1 rounded text-xs font-medium border border-indigo-500/30"
                                        >Admin</span
                                    >
                                {:else}
                                    <span
                                        class="bg-white/5 text-muted px-2 py-1 rounded text-xs font-medium border border-white/10"
                                        >User</span
                                    >
                                {/if}
                            </td>
                            <td class="px-6 py-4">
                                {#if user.is_active}
                                    <span
                                        class="inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium bg-green-500/20 text-green-300 border border-green-500/30"
                                    >
                                        <span
                                            class="w-1.5 h-1.5 rounded-full bg-green-400"
                                        ></span> Active
                                    </span>
                                {:else}
                                    <span
                                        class="inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium bg-red-500/20 text-red-300 border border-red-500/30"
                                    >
                                        <span
                                            class="w-1.5 h-1.5 rounded-full bg-red-400"
                                        ></span> Inactive
                                    </span>
                                {/if}
                            </td>
                            <td class="px-6 py-4 text-right space-x-2">
                                <button
                                    onclick={() => openEditModal(user)}
                                    class="text-muted hover:text-white transition-colors p-1"
                                    title="Edit"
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
                                            d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                                        />
                                    </svg>
                                </button>
                                <button
                                    onclick={() => deleteUser(user)}
                                    class="text-red-400 hover:text-red-300 transition-colors p-1"
                                    title="Delete"
                                    disabled={users.filter(
                                        (u) => u.is_superuser,
                                    ).length <= 1 && user.is_superuser}
                                    class:opacity-50={users.filter(
                                        (u) => u.is_superuser,
                                    ).length <= 1 && user.is_superuser}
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
                                            d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                                        />
                                    </svg>
                                </button>
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    {/if}
</div>

<!-- Modal -->
{#if showModal}
    <div
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm"
        transition:fade={{ duration: 150 }}
    >
        <div
            class="bg-surface border border-border rounded-lg shadow-xl w-full max-w-md p-6 space-y-4"
        >
            <h2 class="text-xl font-bold text-white">
                {editingUser ? "Edit User" : "Create User"}
            </h2>

            <div class="space-y-4">
                <div>
                    <label
                        for="user-email"
                        class="block text-sm font-medium text-muted mb-1"
                        >Email</label
                    >
                    <input
                        id="user-email"
                        type="email"
                        bind:value={formEmail}
                        class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent"
                        placeholder="user@example.com"
                    />
                </div>

                <div>
                    <label
                        for="user-password"
                        class="block text-sm font-medium text-muted mb-1"
                    >
                        {editingUser
                            ? "Password (leave blank to keep)"
                            : "Password"}
                    </label>
                    <input
                        id="user-password"
                        type="password"
                        bind:value={formPassword}
                        class="w-full bg-background border border-border rounded px-3 py-2 text-white focus:outline-none focus:border-accent"
                        placeholder="••••••••"
                    />
                </div>

                <div class="flex items-center gap-2">
                    <label
                        class="flex items-center gap-2 text-sm text-white cursor-pointer"
                    >
                        <input
                            type="checkbox"
                            bind:checked={formIsActive}
                            class="rounded bg-background border-border text-accent focus:ring-accent"
                        />
                        Active
                    </label>
                </div>

                <div class="flex items-center gap-2">
                    <label
                        class="flex items-center gap-2 text-sm text-white cursor-pointer"
                    >
                        <input
                            type="checkbox"
                            bind:checked={formIsSuperuser}
                            class="rounded bg-background border-border text-accent focus:ring-accent"
                        />
                        Superuser (Admin)
                    </label>
                </div>
            </div>

            <div class="flex justify-end gap-3 pt-2">
                <button
                    onclick={() => (showModal = false)}
                    class="px-4 py-2 rounded text-muted hover:text-white hover:bg-white/5 transition-colors"
                >
                    Cancel
                </button>
                <button
                    onclick={handleSubmit}
                    class="px-4 py-2 rounded bg-accent text-white hover:bg-accent/90 transition-colors font-medium"
                >
                    {editingUser ? "Update" : "Create"}
                </button>
            </div>
        </div>
    </div>
{/if}
