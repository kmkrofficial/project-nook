import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Search, Calendar, Users, CheckSquare, Book } from "lucide-react";
import { useSearch, type SearchResult } from "@/lib/hooks/use-search";

const typeIcons: Record<string, React.ElementType> = {
    event: Calendar,
    contact: Users,
    task: CheckSquare,
    journal: Book,
};

const typeColors: Record<string, string> = {
    event: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    contact: "bg-green-500/10 text-green-400 border-green-500/20",
    task: "bg-orange-500/10 text-orange-400 border-orange-500/20",
    journal: "bg-purple-500/10 text-purple-400 border-purple-500/20",
};

const typeRoutes: Record<string, (id: string) => string> = {
    event: () => "/calendar",
    contact: () => "/contacts",
    task: () => "/tasks",
    journal: (id) => `/journal`,
};

export function SearchDialog() {
    const [open, setOpen] = useState(false);
    const [query, setQuery] = useState("");
    const navigate = useNavigate();

    const { data: searchResponse, isLoading } = useSearch(query);

    // Keyboard shortcut: Ctrl+K or /
    const handleKeyDown = useCallback(
        (e: KeyboardEvent) => {
            if ((e.ctrlKey || e.metaKey) && e.key === "k") {
                e.preventDefault();
                setOpen(true);
            }
            if (e.key === "/" && !open && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
                e.preventDefault();
                setOpen(true);
            }
        },
        [open]
    );

    useEffect(() => {
        window.addEventListener("keydown", handleKeyDown);
        return () => window.removeEventListener("keydown", handleKeyDown);
    }, [handleKeyDown]);

    const handleSelect = (result: SearchResult) => {
        const route = typeRoutes[result.type]?.(result.id) || "/";
        navigate(route);
        setOpen(false);
        setQuery("");
    };

    return (
        <>
            <button
                onClick={() => setOpen(true)}
                className="flex items-center gap-2 px-3 py-1.5 text-sm text-muted-foreground bg-muted/50 border border-border rounded-md hover:bg-muted transition-colors w-64"
            >
                <Search className="h-4 w-4" />
                <span className="flex-1 text-left">Search...</span>
                <kbd className="text-xs bg-background border rounded px-1.5 py-0.5">⌘K</kbd>
            </button>

            <Dialog open={open} onOpenChange={setOpen}>
                <DialogContent className="sm:max-w-[550px] p-0 gap-0 overflow-hidden">
                    <div className="flex items-center border-b px-3">
                        <Search className="h-4 w-4 mr-2 text-muted-foreground shrink-0" />
                        <Input
                            placeholder="Search events, contacts, tasks, journal..."
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            className="border-0 focus-visible:ring-0 focus-visible:ring-offset-0 h-12"
                            autoFocus
                        />
                    </div>

                    <div className="max-h-[300px] overflow-y-auto p-2">
                        {isLoading && query && (
                            <div className="px-3 py-6 text-center text-sm text-muted-foreground">
                                Searching...
                            </div>
                        )}

                        {!isLoading && query && searchResponse?.results.length === 0 && (
                            <div className="px-3 py-6 text-center text-sm text-muted-foreground">
                                No results found for "{query}"
                            </div>
                        )}

                        {!query && (
                            <div className="px-3 py-6 text-center text-sm text-muted-foreground">
                                Type to search across all your data
                            </div>
                        )}

                        {searchResponse?.results.map((result, i) => {
                            const Icon = typeIcons[result.type] || Search;
                            return (
                                <button
                                    key={`${result.type}-${result.id}-${i}`}
                                    onClick={() => handleSelect(result)}
                                    className="w-full flex items-start gap-3 px-3 py-2 rounded-md hover:bg-accent text-left transition-colors"
                                >
                                    <Icon className="h-4 w-4 mt-0.5 text-muted-foreground shrink-0" />
                                    <div className="flex-1 min-w-0">
                                        <div className="flex items-center gap-2">
                                            <span className="text-sm font-medium truncate">
                                                {result.title}
                                            </span>
                                            <Badge
                                                variant="outline"
                                                className={`text-[10px] px-1.5 py-0 ${typeColors[result.type] || ""}`}
                                            >
                                                {result.type}
                                            </Badge>
                                        </div>
                                        <p className="text-xs text-muted-foreground truncate mt-0.5">
                                            {result.snippet}
                                        </p>
                                    </div>
                                </button>
                            );
                        })}
                    </div>

                    {searchResponse && searchResponse.total > 0 && (
                        <div className="border-t px-3 py-2 text-xs text-muted-foreground">
                            {searchResponse.total} result{searchResponse.total !== 1 ? "s" : ""}
                        </div>
                    )}
                </DialogContent>
            </Dialog>
        </>
    );
}
