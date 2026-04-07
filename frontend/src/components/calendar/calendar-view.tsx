import { Calendar, dateFnsLocalizer, Views, type View } from 'react-big-calendar'
import { format } from 'date-fns/format'
import { parse } from 'date-fns/parse'
import { startOfWeek } from 'date-fns/startOfWeek'
import { getDay } from 'date-fns/getDay'
import { enUS } from 'date-fns/locale/en-US'
import 'react-big-calendar/lib/css/react-big-calendar.css'
import { useState, useMemo } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { ChevronLeft, ChevronRight, Plus } from 'lucide-react'
import { useCalendar } from '@/lib/hooks/use-calendar'

const locales = {
    'en-US': enUS,
}

const localizer = dateFnsLocalizer({
    format,
    parse,
    startOfWeek,
    getDay,
    locales,
})

export function CalendarView() {
    const [view, setView] = useState<View>(Views.MONTH)
    const [date, setDate] = useState(new Date())

    const { data: apiEvents, isLoading } = useCalendar();

    const events = useMemo(() => {
        if (!apiEvents) return [];
        return apiEvents.map(event => ({
            title: event.summary,
            start: new Date(event.dtstart),
            end: new Date(event.dtend),
            resource: event,
        }));
    }, [apiEvents]);

    const onNavigate = (newDate: Date) => setDate(newDate)
    const onView = (newView: View) => setView(newView)

    if (isLoading) {
        return <div className="p-4">Loading calendar...</div>
    }

    return (
        <Card className="h-full flex flex-col">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
                <CardTitle className="text-xl font-bold">Calendar</CardTitle>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" size="icon" onClick={() => onNavigate(new Date(date.setMonth(date.getMonth() - 1)))}>
                        <ChevronLeft className="h-4 w-4" />
                    </Button>
                    <div className="text-sm font-medium w-32 text-center">
                        {format(date, 'MMMM yyyy')}
                    </div>
                    <Button variant="outline" size="icon" onClick={() => onNavigate(new Date(date.setMonth(date.getMonth() + 1)))}>
                        <ChevronRight className="h-4 w-4" />
                    </Button>
                    <div className="ml-4 border-l pl-4 flex space-x-1">
                        <Button variant={view === Views.MONTH ? 'default' : 'ghost'} onClick={() => onView(Views.MONTH)} size="sm">Month</Button>
                        <Button variant={view === Views.WEEK ? 'default' : 'ghost'} onClick={() => onView(Views.WEEK)} size="sm">Week</Button>
                        <Button variant={view === Views.DAY ? 'default' : 'ghost'} onClick={() => onView(Views.DAY)} size="sm">Day</Button>
                    </div>
                    <Button size="sm" className="ml-4">
                        <Plus className="mr-2 h-4 w-4" /> Add Event
                    </Button>
                </div>
            </CardHeader>
            <CardContent className="flex-1 min-h-[600px]">
                <Calendar
                    localizer={localizer}
                    events={events} // Use mapped events
                    startAccessor="start"
                    endAccessor="end"
                    style={{ height: '100%' }}
                    view={view}
                    date={date}
                    onNavigate={onNavigate}
                    onView={onView}
                    toolbar={false} // Custom toolbar implemented above
                    className="rounded-md border p-4"
                />
            </CardContent>
        </Card>
    )
}
