import { CalendarView } from "@/components/calendar/calendar-view";
import { ShareDialog } from "@/components/share-dialog";

export default function CalendarPage() {
    return (
        <div className="h-full space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-heading font-bold">Calendar</h1>
                <ShareDialog resourcePath="calendar" resourceLabel="Calendar" />
            </div>
            <CalendarView />
        </div>
    );
}
