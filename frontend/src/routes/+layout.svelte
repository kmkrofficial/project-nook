<script lang="ts">
	import favicon from "$lib/assets/favicon.svg";
	import "../app.css";
	import { toast } from "$lib/toast.svelte";
	import { fade, fly } from "svelte/transition";

	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

{#key children}
	<div in:fade={{ duration: 150 }} class="min-h-screen">
		{@render children()}
	</div>
{/key}

<!-- Toast Container -->
<div class="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
	{#each toast.toasts as t (t.id)}
		<div
			transition:fly={{ y: 20, duration: 300 }}
			class="bg-surface border border-border text-white px-4 py-3 rounded shadow-xl flex items-center gap-2"
		>
			<span class="text-sm font-medium">{t.message}</span>
		</div>
	{/each}
</div>
