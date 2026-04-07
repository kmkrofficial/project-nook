import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useState, useEffect } from "react";
import { useJournalEntry, useUpdateJournalEntry } from "@/lib/hooks/use-journal";
import { format } from "date-fns";
import { CalendarIcon, Loader2 } from "lucide-react";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar } from "@/components/ui/calendar"; // Need to check if I have this component
import { cn } from "@/lib/utils";

export default function JournalPage() {
    const [date, setDate] = useState<Date>(new Date());
    const dateStr = format(date, "yyyy-MM-dd");

    // Fetch entry for selected date
    const { data: entry, isLoading } = useJournalEntry(dateStr);
    const updateEntry = useUpdateJournalEntry();

    const [content, setContent] = useState("");
    const [isSaving, setIsSaving] = useState(false);

    // Sync content when entry loads
    useEffect(() => {
        if (entry) {
            setContent(entry.content);
        } else if (!isLoading) {
            setContent(""); // Reset if no entry found/loaded
        }
    }, [entry, isLoading]);

    const handleSave = () => {
        setIsSaving(true);
        updateEntry.mutate({ date: dateStr, content }, {
            onSettled: () => setIsSaving(false)
        });
    };

    return (
        <div className="space-y-6 h-full flex flex-col">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-heading font-bold">Journal</h1>
                <div className="flex items-center gap-2">
                    <Popover>
                        <PopoverTrigger asChild>
                            <Button
                                variant={"outline"}
                                className={cn(
                                    "w-[240px] justify-start text-left font-normal",
                                    !date && "text-muted-foreground"
                                )}
                            >
                                <CalendarIcon className="mr-2 h-4 w-4" />
                                {date ? format(date, "PPP") : <span>Pick a date</span>}
                            </Button>
                        </PopoverTrigger>
                        <PopoverContent className="w-auto p-0" align="end">
                            <Calendar
                                mode="single"
                                selected={date}
                                onSelect={(d: Date | undefined) => d && setDate(d)}
                                initialFocus
                            />
                        </PopoverContent>
                    </Popover>

                    <Button onClick={handleSave} disabled={isSaving}>
                        {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                        Save Entry
                    </Button>
                </div>
            </div>
            <Card className="flex-1 p-6">
                {isLoading ? (
                    <div className="flex items-center justify-center h-full">
                        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                    </div>
                ) : (
                    <textarea
                        className="w-full h-full resize-none bg-transparent border-none focus:ring-0 text-lg leading-relaxed placeholder:text-muted-foreground outline-none"
                        placeholder="Write your thoughts..."
                        value={content}
                        onChange={(e) => setContent(e.target.value)}
                    />
                )}
            </Card>
        </div>
    );
}
