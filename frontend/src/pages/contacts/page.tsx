import { columns } from "@/components/contacts/columns";
import { DataTable } from "@/components/tasks/data-table"; // Reuse table component
import { useContacts } from "@/lib/hooks/use-contacts";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";
import { ShareDialog } from "@/components/share-dialog";

export default function ContactsPage() {
    const { data: contacts, isLoading, isError } = useContacts();

    if (isLoading) {
        return <div>Loading contacts...</div>;
    }

    if (isError) {
        return <div>Error loading contacts.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-heading font-bold">Contacts</h1>
                <div className="flex items-center gap-2">
                    <ShareDialog resourcePath="contacts" resourceLabel="Contacts" />
                    <Button>
                        <Plus className="mr-2 h-4 w-4" /> Add Contact
                    </Button>
                </div>
            </div>
            <DataTable columns={columns} data={contacts || []} />
        </div>
    );
}
