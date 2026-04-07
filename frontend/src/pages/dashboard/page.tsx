import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { OverviewChart } from "@/components/overview-chart";
import { RecentSales } from "@/components/recent-sales";
import { useTasks } from "@/lib/hooks/use-tasks";
import { useCalendar } from "@/lib/hooks/use-calendar";
import { useJournalEntries } from "@/lib/hooks/use-journal";

export default function DashboardPage() {
    const { data: tasks } = useTasks();
    const { data: events } = useCalendar();
    const { data: journalEntries } = useJournalEntries();

    const activeTasksCount = tasks?.filter(t => !t.completed).length || 0;
    const upcomingEventsCount = events?.filter(e => new Date(e.dtstart) > new Date()).length || 0;
    const journalCount = journalEntries?.length || 0;

    return (
        <div className="space-y-6">
            <h1 className="text-3xl font-heading font-bold">Dashboard</h1>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                        <CardTitle className="text-sm font-medium">Active Tasks</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">{activeTasksCount}</div>
                    </CardContent>
                </Card>
                <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                        <CardTitle className="text-sm font-medium">Upcoming Events</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">{upcomingEventsCount}</div>
                    </CardContent>
                </Card>
                <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                        <CardTitle className="text-sm font-medium">Journal Entries</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">{journalCount}</div>
                    </CardContent>
                </Card>
            </div>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
                <OverviewChart />
                <Card className="md:col-span-3">
                    <CardHeader>
                        <CardTitle>Recent Activity</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <RecentSales />
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}
