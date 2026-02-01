<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type User } from '$lib/api';
  
  let users = $state<User[]>([]);
  let loading = $state(true);

  onMount(async () => {
    try {
        // Mock data if backend connection fails for Phase 4 Demo
        // real call: const data = await api.get<User[]>('/users');
        // users = data;
        
        // Simulating data for UI dev
        users = [
            { id: 1, email: 'admin@nook.com', is_active: true, role: { name: 'admin', permissions: {} } },
            { id: 2, email: 'user@nook.com', is_active: true, role: { name: 'viewer', permissions: {} } }
        ] as User[];
    } catch (e) {
        console.error(e);
    } finally {
        loading = false;
    }
  });
</script>

<div class="flex h-screen bg-background text-primary">
  <!-- Sidebar -->
  <aside class="w-64 bg-surface border-r border-border flex flex-col">
    <div class="p-6 border-b border-border">
      <h2 class="text-xl font-bold tracking-tight">Nook Admin</h2>
    </div>
    <nav class="flex-1 p-4 space-y-1">
      <a href="/admin" class="block px-4 py-2 bg-white/5 text-white rounded font-medium">Users</a>
      <a href="/settings" class="block px-4 py-2 text-muted hover:text-white hover:bg-white/5 rounded transition-colors">Settings</a>
      <a href="/audit" class="block px-4 py-2 text-muted hover:text-white hover:bg-white/5 rounded transition-colors">Logs</a>
    </nav>
    <div class="p-4 border-t border-border">
      <div class="text-xs text-muted">v0.1.0-alpha</div>
    </div>
  </aside>

  <!-- Main Content -->
  <main class="flex-1 overflow-auto p-8">
    <header class="flex justify-between items-center mb-8">
      <div>
        <h1 class="text-3xl font-bold">Users</h1>
        <p class="text-muted mt-1">Manage access and roles.</p>
      </div>
      <button class="bg-accent hover:bg-blue-600 text-white px-4 py-2 rounded font-medium transition-colors">
        Add User
      </button>
    </header>

    <div class="bg-surface border border-border rounded-lg overflow-hidden">
        {#if loading}
            <div class="p-8 text-center text-muted">Loading...</div>
        {:else}
            <table class="w-full text-left">
                <thead class="bg-white/5 text-muted uppercase text-xs font-semibold">
                    <tr>
                        <th class="px-6 py-4">User</th>
                        <th class="px-6 py-4">Role</th>
                        <th class="px-6 py-4">Status</th>
                        <th class="px-6 py-4 text-right">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-border">
                    {#each users as user}
                    <tr class="hover:bg-white/5 transition-colors">
                        <td class="px-6 py-4">
                            <div class="font-medium text-white">{user.email}</div>
                            <div class="text-xs text-muted">ID: {user.id}</div>
                        </td>
                        <td class="px-6 py-4">
                            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-900/30 text-blue-400">
                                {user.role?.name || 'User'}
                            </span>
                        </td>
                        <td class="px-6 py-4">
                            {#if user.is_active}
                                <span class="text-green-500 text-sm">Active</span>
                            {:else}
                                <span class="text-red-500 text-sm">Inactive</span>
                            {/if}
                        </td>
                        <td class="px-6 py-4 text-right">
                             <button class="text-muted hover:text-white">Edit</button>
                        </td>
                    </tr>
                    {/each}
                </tbody>
            </table>
        {/if}
    </div>
  </main>
</div>
