<script lang="ts">
	import favicon from "$lib/assets/favicon.svg";
	import "../app.css";
	import { toast } from "$lib/toast.svelte";
	import { userState } from "$lib/state/user.svelte";
	import { fade, fly } from "svelte/transition";
	import { page } from "$app/stores";
	import { onMount } from "svelte";

	let { children } = $props();

	let isSidebarOpen = $state(true);
	// Routes that should NOT show the sidebar/header
	const isAuthRoute = $derived(
		$page.url.pathname.startsWith("/login") ||
			$page.url.pathname.startsWith("/setup") ||
			$page.url.pathname === "/",
	);

	onMount(() => {
		userState.init();
	});

	function toggleSidebar() {
		isSidebarOpen = !isSidebarOpen;
	}
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

{#if isAuthRoute || userState.loading}
	<div class="min-h-screen">
		{@render children()}
	</div>
{:else}
	<div class="flex h-screen bg-background overflow-hidden">
		<!-- Sidebar -->
		<aside
			class="bg-surface border-r border-border transition-all duration-300 flex flex-col"
			class:w-64={isSidebarOpen}
			class:w-16={!isSidebarOpen}
		>
			<div
				class="h-16 flex items-center justify-center border-b border-border"
			>
				{#if isSidebarOpen}
					<span class="text-xl font-bold text-white tracking-wider"
						>PROJECT NOOK</span
					>
				{:else}
					<span class="text-xl font-bold text-white">PN</span>
				{/if}
			</div>

			<nav class="flex-1 p-4 space-y-2">
				<a
					href="/dashboard"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname === "/dashboard"}
					class:text-white={$page.url.pathname === "/dashboard"}
				>
					<svg
						class="w-5 h-5"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"
						/></svg
					>
					{#if isSidebarOpen}<span>Dashboard</span>{/if}
				</a>
				<a
					href="/calendar"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname.startsWith(
						"/calendar",
					)}
					class:text-white={$page.url.pathname.startsWith(
						"/calendar",
					)}
				>
					<svg
						class="w-5 h-5"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
						/></svg
					>
					{#if isSidebarOpen}<span>Calendar</span>{/if}
				</a>
				<a
					href="/contacts"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname.startsWith(
						"/contacts",
					)}
					class:text-white={$page.url.pathname.startsWith(
						"/contacts",
					)}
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
							d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
						/>
					</svg>
					{#if isSidebarOpen}<span>Contacts</span>{/if}
				</a>
				<a
					href="/tasks"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname.startsWith("/tasks")}
					class:text-white={$page.url.pathname.startsWith("/tasks")}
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
							d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
						/>
					</svg>
					{#if isSidebarOpen}<span>Tasks</span>{/if}
				</a>
				<a
					href="/journal"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname.startsWith(
						"/journal",
					)}
					class:text-white={$page.url.pathname.startsWith("/journal")}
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
					{#if isSidebarOpen}<span>Journal</span>{/if}
				</a>

				<div class="my-4 border-t border-border"></div>

				<a
					href="/settings"
					class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
					class:bg-white-10={$page.url.pathname.startsWith(
						"/settings",
					)}
					class:text-white={$page.url.pathname.startsWith(
						"/settings",
					)}
				>
					<svg
						class="w-5 h-5"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
						/><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
						/></svg
					>
					{#if isSidebarOpen}<span>Settings</span>{/if}
				</a>

				{#if userState.current?.is_superuser}
					<div class="my-4 border-t border-border"></div>
					<a
						href="/admin/users"
						class="flex items-center gap-3 px-3 py-2 rounded text-muted hover:bg-white/5 hover:text-white transition-colors"
						class:bg-white-10={$page.url.pathname.startsWith(
							"/admin",
						)}
						class:text-white={$page.url.pathname.startsWith(
							"/admin",
						)}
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
						{#if isSidebarOpen}<span>Users</span>{/if}
					</a>
				{/if}
			</nav>

			<div class="p-4 border-t border-border">
				<button
					onclick={() => userState.logout()}
					class="flex items-center gap-3 w-full px-3 py-2 rounded text-red-400 hover:bg-red-500/10 transition-colors"
				>
					<svg
						class="w-5 h-5"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
						/></svg
					>
					{#if isSidebarOpen}<span>Log Out</span>{/if}
				</button>
			</div>
		</aside>

		<!-- Main Content -->
		<main class="flex-1 flex flex-col relative overflow-hidden">
			<!-- Header -->
			<header
				class="h-16 bg-surface border-b border-border flex items-center justify-between px-6"
			>
				<button
					onclick={toggleSidebar}
					aria-label="Toggle sidebar"
					class="text-muted hover:text-white transition-colors"
				>
					<svg
						class="w-6 h-6"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 6h16M4 12h16M4 18h16"
						/></svg
					>
				</button>

				<div class="flex items-center gap-4">
					<div class="text-sm text-right">
						<div class="text-white font-medium">
							{userState.current?.email || "User"}
						</div>
						<div class="text-xs text-muted">Online</div>
					</div>
					<div
						class="w-8 h-8 rounded-full bg-accent flex items-center justify-center text-white font-bold"
					>
						{userState.current?.email?.[0].toUpperCase() || "U"}
					</div>
				</div>
			</header>

			<!-- Page Content -->
			<div class="flex-1 overflow-auto bg-background p-6">
				{#key children}
					<div in:fade={{ duration: 150 }}>
						{@render children()}
					</div>
				{/key}
			</div>
		</main>
	</div>
{/if}

<!-- Toast Container -->
<div
	class="fixed bottom-4 right-4 z-50 flex flex-col gap-2 pointer-events-none"
>
	{#each toast.toasts as t (t.id)}
		<div
			transition:fly={{ y: 20, duration: 300 }}
			class="bg-surface border border-border text-white px-4 py-3 rounded shadow-xl flex items-center gap-2 pointer-events-auto"
		>
			<span class="text-sm font-medium">{t.message}</span>
		</div>
	{/each}
</div>

<style>
	:global(.bg-white-10) {
		background-color: rgba(255, 255, 255, 0.1);
	}
</style>
