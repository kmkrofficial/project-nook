import { Sidebar } from "@/components/sidebar";
import { Outlet } from "react-router-dom";
import { SearchDialog } from "@/components/search-dialog";
import { ThemeToggle } from "@/components/theme-toggle";
import { KeyboardShortcutsDialog } from "@/components/keyboard-shortcuts-dialog";
import { useKeyboardShortcuts } from "@/lib/hooks/use-keyboard-shortcuts";
import { MobileNav } from "@/components/mobile-nav";

export default function DashboardLayout() {
    const { helpOpen, setHelpOpen } = useKeyboardShortcuts();

    return (
        <div className="min-h-screen bg-background text-foreground">
            <Sidebar />
            <div className="md:pl-64 flex flex-col min-h-screen">
                <header className="h-14 border-b flex items-center px-4 md:px-6 sticky top-0 bg-background/95 backdrop-blur z-10">
                    <MobileNav />
                    <SearchDialog />
                    <div className="ml-auto flex items-center space-x-2">
                        <ThemeToggle />
                    </div>
                </header>
                <main className="flex-1 p-4 md:p-6 overflow-y-auto">
                    <Outlet />
                </main>
            </div>
            <KeyboardShortcutsDialog open={helpOpen} onOpenChange={setHelpOpen} />
        </div>
    );
}
