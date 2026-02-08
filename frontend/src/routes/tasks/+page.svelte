<script lang="ts">
    import { onMount } from "svelte";
    import { api } from "$lib/api";
    import { toast } from "$lib/toast.svelte";

    interface Task {
        id: string;
        text: string;
        completed: boolean;
        priority: "low" | "normal" | "high";
        created_at: string;
    }

    let tasks = $state<Task[]>([]);
    let loading = $state(true);
    let newTaskText = $state("");
    let newTaskPriority = $state<"low" | "normal" | "high">("normal");
    let filter = $state<"all" | "active" | "completed">("all");

    let filteredTasks = $derived(() => {
        switch (filter) {
            case "active":
                return tasks.filter((t) => !t.completed);
            case "completed":
                return tasks.filter((t) => t.completed);
            default:
                return tasks;
        }
    });

    let stats = $derived(() => ({
        total: tasks.length,
        active: tasks.filter((t) => !t.completed).length,
        completed: tasks.filter((t) => t.completed).length,
    }));

    async function loadTasks() {
        try {
            loading = true;
            tasks = await api.get<Task[]>("/tasks");
        } catch (e) {
            toast.error("Failed to load tasks");
        } finally {
            loading = false;
        }
    }

    async function createTask() {
        if (!newTaskText.trim()) return;

        try {
            const task = await api.post<Task>("/tasks", {
                text: newTaskText.trim(),
                priority: newTaskPriority,
            });
            tasks = [task, ...tasks];
            newTaskText = "";
            newTaskPriority = "normal";
        } catch (e) {
            toast.error("Failed to create task");
        }
    }

    async function toggleTask(task: Task) {
        try {
            const updated = await api.put<Task>(`/tasks/${task.id}`, {
                completed: !task.completed,
            });
            tasks = tasks.map((t) => (t.id === task.id ? updated : t));
        } catch (e) {
            toast.error("Failed to update task");
        }
    }

    async function deleteTask(taskId: string) {
        try {
            await api.del(`/tasks/${taskId}`);
            tasks = tasks.filter((t) => t.id !== taskId);
        } catch (e) {
            toast.error("Failed to delete task");
        }
    }

    function getPriorityColor(priority: string): string {
        switch (priority) {
            case "high":
                return "#ef4444";
            case "low":
                return "#71717a";
            default:
                return "#3b82f6";
        }
    }

    function handleKeydown(e: KeyboardEvent) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            createTask();
        }
    }

    onMount(() => {
        loadTasks();
    });
</script>

<div class="tasks-page">
    <header class="page-header">
        <div class="header-content">
            <h1>Tasks</h1>
            <div class="stats">
                <span class="stat">{stats().active} active</span>
                <span class="divider">·</span>
                <span class="stat">{stats().completed} done</span>
            </div>
        </div>
    </header>

    <!-- Add Task Form -->
    <div class="add-task-form">
        <div class="input-row">
            <input
                type="text"
                placeholder="What needs to be done?"
                bind:value={newTaskText}
                onkeydown={handleKeydown}
            />
            <select bind:value={newTaskPriority} class="priority-select">
                <option value="low">Low</option>
                <option value="normal">Normal</option>
                <option value="high">High</option>
            </select>
            <button
                class="add-btn"
                onclick={createTask}
                disabled={!newTaskText.trim()}
                aria-label="Add task"
            >
                <svg
                    width="20"
                    height="20"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                >
                    <path d="M12 5v14M5 12h14" />
                </svg>
            </button>
        </div>
    </div>

    <!-- Filters -->
    <div class="filters">
        <button class:active={filter === "all"} onclick={() => (filter = "all")}
            >All</button
        >
        <button
            class:active={filter === "active"}
            onclick={() => (filter = "active")}>Active</button
        >
        <button
            class:active={filter === "completed"}
            onclick={() => (filter = "completed")}>Completed</button
        >
    </div>

    <!-- Task List -->
    <div class="task-list">
        {#if loading}
            {#each [1, 2, 3, 4, 5] as _}
                <div class="skeleton-task">
                    <div class="skeleton w-5 h-5 rounded"></div>
                    <div class="skeleton h-4 flex-1"></div>
                </div>
            {/each}
        {:else if filteredTasks().length === 0}
            <div class="empty-state">
                {#if filter === "all"}
                    <svg
                        width="48"
                        height="48"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.5"
                    >
                        <path d="M9 11l3 3L22 4" />
                        <path
                            d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"
                        />
                    </svg>
                    <p>No tasks yet</p>
                    <span>Add a task above to get started</span>
                {:else if filter === "active"}
                    <p>No active tasks</p>
                    <span>All caught up! 🎉</span>
                {:else}
                    <p>No completed tasks</p>
                    <span>Complete some tasks to see them here</span>
                {/if}
            </div>
        {:else}
            {#each filteredTasks() as task (task.id)}
                <div class="task-item" class:completed={task.completed}>
                    <button class="checkbox" onclick={() => toggleTask(task)}>
                        {#if task.completed}
                            <svg
                                width="16"
                                height="16"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                stroke-width="2"
                            >
                                <path d="M20 6L9 17l-5-5" />
                            </svg>
                        {/if}
                    </button>

                    <span class="task-text">{task.text}</span>

                    <span
                        class="priority-badge"
                        style="background: {getPriorityColor(
                            task.priority,
                        )}20; color: {getPriorityColor(task.priority)}"
                    >
                        {task.priority}
                    </span>

                    <button
                        class="delete-btn"
                        onclick={() => deleteTask(task.id)}
                        aria-label="Delete task"
                    >
                        <svg
                            width="16"
                            height="16"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="2"
                        >
                            <path
                                d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2"
                            />
                        </svg>
                    </button>
                </div>
            {/each}
        {/if}
    </div>
</div>

<style>
    .tasks-page {
        max-width: 700px;
        margin: 0 auto;
        padding: 2rem;
    }

    .page-header {
        margin-bottom: 2rem;
    }

    .header-content {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
    }

    .page-header h1 {
        font-size: 1.75rem;
        font-weight: 600;
        color: #fff;
        margin: 0;
    }

    .stats {
        font-size: 0.875rem;
        color: #71717a;
    }

    .stats .divider {
        margin: 0 0.5rem;
    }

    /* Add Task Form */
    .add-task-form {
        background: #09090b;
        border: 1px solid #27272a;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1.5rem;
    }

    .input-row {
        display: flex;
        gap: 0.75rem;
    }

    .input-row input {
        flex: 1;
        background: #000;
        border: 1px solid #27272a;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.9375rem;
        color: #fff;
        outline: none;
        transition: border-color 0.15s;
    }

    .input-row input:focus {
        border-color: #3b82f6;
    }

    .input-row input::placeholder {
        color: #52525b;
    }

    .priority-select {
        background: #000;
        border: 1px solid #27272a;
        border-radius: 8px;
        padding: 0 1rem;
        font-size: 0.875rem;
        color: #a1a1aa;
        cursor: pointer;
        outline: none;
    }

    .priority-select:focus {
        border-color: #3b82f6;
    }

    .add-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 44px;
        height: 44px;
        background: #3b82f6;
        border: none;
        border-radius: 8px;
        color: #fff;
        cursor: pointer;
        transition: all 0.15s;
    }

    .add-btn:hover:not(:disabled) {
        background: #2563eb;
    }

    .add-btn:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }

    /* Filters */
    .filters {
        display: flex;
        gap: 0.5rem;
        margin-bottom: 1.5rem;
    }

    .filters button {
        padding: 0.5rem 1rem;
        background: transparent;
        border: 1px solid #27272a;
        border-radius: 6px;
        font-size: 0.875rem;
        color: #71717a;
        cursor: pointer;
        transition: all 0.15s;
    }

    .filters button:hover {
        background: #18181b;
        color: #fff;
    }

    .filters button.active {
        background: #27272a;
        color: #fff;
        border-color: #3f3f46;
    }

    /* Task List */
    .task-list {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .task-item {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.875rem 1rem;
        background: #09090b;
        border: 1px solid #27272a;
        border-radius: 10px;
        transition: all 0.15s;
    }

    .task-item:hover {
        border-color: #3f3f46;
    }

    .task-item.completed {
        opacity: 0.6;
    }

    .task-item.completed .task-text {
        text-decoration: line-through;
        color: #71717a;
    }

    .checkbox {
        width: 22px;
        height: 22px;
        border: 2px solid #3f3f46;
        border-radius: 6px;
        background: transparent;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        transition: all 0.15s;
        flex-shrink: 0;
    }

    .checkbox:hover {
        border-color: #3b82f6;
    }

    .task-item.completed .checkbox {
        background: #3b82f6;
        border-color: #3b82f6;
        color: #fff;
    }

    .task-text {
        flex: 1;
        font-size: 0.9375rem;
        color: #fff;
    }

    .priority-badge {
        font-size: 0.6875rem;
        font-weight: 500;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .delete-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        background: transparent;
        border: none;
        border-radius: 6px;
        color: #52525b;
        cursor: pointer;
        opacity: 0;
        transition: all 0.15s;
    }

    .task-item:hover .delete-btn {
        opacity: 1;
    }

    .delete-btn:hover {
        background: rgba(239, 68, 68, 0.1);
        color: #ef4444;
    }

    /* Empty State */
    .empty-state {
        text-align: center;
        padding: 3rem 1rem;
        color: #52525b;
    }

    .empty-state svg {
        margin-bottom: 1rem;
    }

    .empty-state p {
        font-size: 1rem;
        color: #a1a1aa;
        margin: 0 0 0.25rem;
    }

    .empty-state span {
        font-size: 0.875rem;
    }

    /* Skeleton */
    .skeleton-task {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.875rem 1rem;
        background: #09090b;
        border: 1px solid #27272a;
        border-radius: 10px;
    }

    .skeleton {
        background: #27272a;
        border-radius: 4px;
        animation: pulse 1.5s ease-in-out infinite;
    }

    @keyframes pulse {
        0%,
        100% {
            opacity: 0.4;
        }
        50% {
            opacity: 0.7;
        }
    }

    .w-5 {
        width: 20px;
    }
    .h-5 {
        height: 20px;
    }
    .h-4 {
        height: 16px;
    }
    .flex-1 {
        flex: 1;
    }
    .rounded {
        border-radius: 6px;
    }
</style>
