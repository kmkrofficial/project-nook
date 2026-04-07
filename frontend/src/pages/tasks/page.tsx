import { columns } from "@/components/tasks/columns";
import { DataTable } from "@/components/tasks/data-table";
import { useTasks } from "@/lib/hooks/use-tasks";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

export default function TasksPage() {
    const { data: tasks, isLoading, isError } = useTasks();

    if (isLoading) {
        return <div>Loading tasks...</div>;
    }

    if (isError) {
        return <div>Error loading tasks.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-heading font-bold">Tasks</h1>
                <Button>
                    <Plus className="mr-2 h-4 w-4" /> Add Task
                </Button>
            </div>
            <DataTable columns={columns} data={tasks || []} />
        </div>
    );
}
