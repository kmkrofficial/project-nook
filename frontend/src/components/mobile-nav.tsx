import { useState } from "react";
import { Menu, X, LayoutDashboard, Calendar, CheckSquare, Book, Users, Settings } from "lucide-react";
import { NavLink } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const links = [
    { name: "Dashboard", href: "/", icon: LayoutDashboard },
    { name: "Calendar", href: "/calendar", icon: Calendar },
    { name: "Tasks", href: "/tasks", icon: CheckSquare },
    { name: "Journal", href: "/journal", icon: Book },
    { name: "Contacts", href: "/contacts", icon: Users },
    { name: "Settings", href: "/settings", icon: Settings },
];

export function MobileNav() {
    const [open, setOpen] = useState(false);

    return (
        <div className="md:hidden">
            <Button
                variant="ghost"
                size="icon"
                onClick={() => setOpen(true)}
                aria-label="Open navigation"
                className="h-9 w-9"
            >
                <Menu className="h-5 w-5" />
            </Button>

            {open && (
                <>
                    {/* backdrop */}
                    <div
                        className="fixed inset-0 z-40 bg-black/50"
                        onClick={() => setOpen(false)}
                    />
                    {/* drawer */}
                    <nav className="fixed inset-y-0 left-0 z-50 w-64 bg-card border-r shadow-lg animate-in slide-in-from-left duration-200">
                        <div className="flex items-center justify-between p-4 border-b">
                            <span className="font-semibold text-lg">Project Nook</span>
                            <Button
                                variant="ghost"
                                size="icon"
                                onClick={() => setOpen(false)}
                                aria-label="Close navigation"
                            >
                                <X className="h-5 w-5" />
                            </Button>
                        </div>
                        <div className="p-4 space-y-1">
                            {links.map((link) => (
                                <NavLink
                                    key={link.href}
                                    to={link.href}
                                    onClick={() => setOpen(false)}
                                    className={({ isActive }) =>
                                        cn(
                                            "flex items-center rounded-md px-3 py-2 text-sm font-medium hover:bg-accent hover:text-accent-foreground transition-colors",
                                            isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground"
                                        )
                                    }
                                >
                                    <link.icon className="mr-2 h-4 w-4" />
                                    {link.name}
                                </NavLink>
                            ))}
                        </div>
                    </nav>
                </>
            )}
        </div>
    );
}
