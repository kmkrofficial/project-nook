import type { ColumnDef } from "@tanstack/react-table"
import { MoreHorizontal } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { type Task } from "@/lib/hooks/use-tasks"
import { Badge } from "@/components/ui/badge"

export { type Task } // Export for other uses if needed

export const columns: ColumnDef<Task>[] = [
    {
        accessorKey: "text",
        header: "Task",
    },
    {
        accessorKey: "completed",
        header: "Status",
        cell: ({ row }) => {
            const completed = row.getValue("completed") as boolean
            return (
                <Badge variant={completed ? "secondary" : "default"}>
                    {completed ? "Completed" : "Pending"}
                </Badge>
            )
        }
    },
    {
        accessorKey: "priority",
        header: "Priority",
        cell: ({ row }) => {
            const priority = row.getValue("priority") as string
            return (
                <Badge variant="outline" className="capitalize">
                    {priority}
                </Badge>
            )
        }
    },
    {
        id: "actions",
        cell: ({ row }) => {
            const task = row.original

            return (
                <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                        <Button variant="ghost" className="h-8 w-8 p-0">
                            <span className="sr-only">Open menu</span>
                            <MoreHorizontal className="h-4 w-4" />
                        </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                        <DropdownMenuLabel>Actions</DropdownMenuLabel>
                        <DropdownMenuItem
                            onClick={() => navigator.clipboard.writeText(task.id)}
                        >
                            Copy task ID
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem>Mark as {task.completed ? "Pending" : "Complete"}</DropdownMenuItem>
                        <DropdownMenuItem className="text-destructive">Delete</DropdownMenuItem>
                    </DropdownMenuContent>
                </DropdownMenu>
            )
        },
    },
]
