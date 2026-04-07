import { Dialog, DialogContent } from "@/components/ui/dialog";
import { SHORTCUT_LIST } from "@/lib/hooks/use-keyboard-shortcuts";

interface KeyboardShortcutsDialogProps {
    open: boolean;
    onOpenChange: (open: boolean) => void;
}

export function KeyboardShortcutsDialog({ open, onOpenChange }: KeyboardShortcutsDialogProps) {
    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-[420px]">
                <h2 className="text-lg font-semibold mb-4">Keyboard Shortcuts</h2>
                <div className="space-y-2">
                    {SHORTCUT_LIST.map((s) => (
                        <div key={s.keys} className="flex items-center justify-between py-1.5">
                            <span className="text-sm text-muted-foreground">{s.description}</span>
                            <kbd className="text-xs font-mono bg-muted border rounded px-2 py-1">{s.keys}</kbd>
                        </div>
                    ))}
                </div>
            </DialogContent>
        </Dialog>
    );
}
