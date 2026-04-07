import { useState } from "react";
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogDescription,
    DialogFooter,
    DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Share2, Trash2 } from "lucide-react";
import { useShares, useCreateShare, useDeleteShare, type Share } from "@/lib/hooks/use-shares";

interface ShareDialogProps {
    resourcePath: string;
    resourceLabel: string;
}

const permissionColors: Record<string, string> = {
    READ: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    WRITE: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
    ADMIN: "bg-red-500/10 text-red-400 border-red-500/20",
};

export function ShareDialog({ resourcePath, resourceLabel }: ShareDialogProps) {
    const [open, setOpen] = useState(false);
    const [email, setEmail] = useState("");
    const [permission, setPermission] = useState<"READ" | "WRITE" | "ADMIN">("READ");
    const [error, setError] = useState("");

    const { data: shares } = useShares();
    const createShare = useCreateShare();
    const deleteShare = useDeleteShare();

    const filteredShares = shares?.filter((s) => s.resource_path === resourcePath) || [];

    const handleCreate = async () => {
        setError("");
        if (!email) return;

        try {
            await createShare.mutateAsync({
                shared_with_email: email,
                resource_path: resourcePath,
                permission_level: permission,
            });
            setEmail("");
        } catch (err: any) {
            setError(err.response?.data?.detail || "Failed to create share");
        }
    };

    const handleDelete = async (shareId: number) => {
        try {
            await deleteShare.mutateAsync(shareId);
        } catch (err: any) {
            setError(err.response?.data?.detail || "Failed to revoke share");
        }
    };

    return (
        <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
                <Button variant="outline" size="sm">
                    <Share2 className="mr-2 h-4 w-4" />
                    Share
                </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[425px]">
                <DialogHeader>
                    <DialogTitle>Share {resourceLabel}</DialogTitle>
                    <DialogDescription>
                        Invite others to access your {resourceLabel.toLowerCase()}.
                    </DialogDescription>
                </DialogHeader>

                <div className="space-y-4 py-4">
                    {error && (
                        <div className="p-2 text-sm text-red-500 bg-red-500/10 rounded-md border border-red-500/20">
                            {error}
                        </div>
                    )}

                    <div className="flex gap-2">
                        <div className="flex-1">
                            <Label htmlFor="share-email" className="sr-only">
                                Email
                            </Label>
                            <Input
                                id="share-email"
                                type="email"
                                placeholder="user@example.com"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                onKeyDown={(e) => e.key === "Enter" && handleCreate()}
                            />
                        </div>
                        <select
                            value={permission}
                            onChange={(e) => setPermission(e.target.value as "READ" | "WRITE" | "ADMIN")}
                            className="bg-background border border-input rounded-md px-2 text-sm"
                        >
                            <option value="READ">Read</option>
                            <option value="WRITE">Write</option>
                            <option value="ADMIN">Admin</option>
                        </select>
                        <Button onClick={handleCreate} disabled={createShare.isPending || !email}>
                            Share
                        </Button>
                    </div>

                    {filteredShares.length > 0 && (
                        <div className="space-y-2">
                            <Label className="text-xs text-muted-foreground">Shared with</Label>
                            {filteredShares.map((share: Share) => (
                                <div
                                    key={share.id}
                                    className="flex items-center justify-between py-2 px-3 rounded-md bg-muted/50"
                                >
                                    <div className="flex items-center gap-2">
                                        <span className="text-sm">{share.shared_with_email}</span>
                                        <Badge variant="outline" className={`text-[10px] ${permissionColors[share.permission_level] || ""}`}>
                                            {share.permission_level}
                                        </Badge>
                                    </div>
                                    <Button
                                        variant="ghost"
                                        size="icon"
                                        className="h-8 w-8 text-muted-foreground hover:text-destructive"
                                        onClick={() => handleDelete(share.id)}
                                    >
                                        <Trash2 className="h-4 w-4" />
                                    </Button>
                                </div>
                            ))}
                        </div>
                    )}

                    {filteredShares.length === 0 && (
                        <p className="text-sm text-muted-foreground text-center py-2">
                            Not shared with anyone yet
                        </p>
                    )}
                </div>
            </DialogContent>
        </Dialog>
    );
}
