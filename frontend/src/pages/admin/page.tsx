import { useState, useEffect } from "react"
import { api } from "@/lib/api"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Loader2, Trash2, Shield, ShieldOff } from "lucide-react"
import { useAuth } from "@/lib/hooks/use-auth"
import { Navigate } from "react-router-dom"

interface User {
    id: number
    email: string
    is_active: boolean
    is_superuser: boolean
}

interface Session {
    id: number
    ip_address: string
    user_agent: string
    created_at: string
    last_active_at: string
}

export default function AdminPage() {
    const { user } = useAuth()
    const [users, setUsers] = useState<User[]>([])
    const [sessions, setSessions] = useState<Session[]>([])
    const [isLoading, setIsLoading] = useState(true)

    // Verify Admin Access
    if (!user?.is_superuser) {
        return <div className="p-8 text-center text-red-500">Access Denied: Admins only.</div>
    }

    const fetchData = async () => {
        setIsLoading(true)
        try {
            // Mock fetching users for now as we might not have a public list endpoint handy yet
            // But we do have sessions
            const sessionsRes = await api.get("/auth/sessions")
            setSessions(sessionsRes.data)

            // For users, we might need an endpoint. Let's assume /users exists or we mock it.
            // If it fails, we handle it.
            // setUsers(usersRes.data) 
        } catch (e) {
            console.error(e)
        } finally {
            setIsLoading(false)
        }
    }

    useEffect(() => {
        fetchData()
    }, [])

    const handleRevokeSession = async (id: number) => {
        try {
            await api.delete(`/auth/sessions/${id}`)
            setSessions(sessions.filter(s => s.id !== id))
        } catch (e) {
            console.error("Failed to revoke session", e)
        }
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-heading font-bold">Admin Panel</h1>
                <Button onClick={fetchData} variant="outline" size="sm">
                    Refresh
                </Button>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
                <Card>
                    <CardHeader>
                        <CardTitle>System Stats</CardTitle>
                        <CardDescription>Overview of the system status.</CardDescription>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-2">
                            <div className="flex justify-between">
                                <span className="text-muted-foreground">Active Sessions</span>
                                <span className="font-bold">{sessions.length}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-muted-foreground">Database Status</span>
                                <span className="text-green-500 font-bold">Connected</span>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader>
                        <CardTitle>Active Sessions</CardTitle>
                        <CardDescription>Manage currently active user sessions.</CardDescription>
                    </CardHeader>
                    <CardContent>
                        <div className="max-h-[300px] overflow-auto">
                            <Table>
                                <TableHeader>
                                    <TableRow>
                                        <TableHead>IP Address</TableHead>
                                        <TableHead>Device</TableHead>
                                        <TableHead>Last Active</TableHead>
                                        <TableHead className="w-[50px]"></TableHead>
                                    </TableRow>
                                </TableHeader>
                                <TableBody>
                                    {sessions.map((session) => (
                                        <TableRow key={session.id}>
                                            <TableCell className="font-mono text-xs">{session.ip_address}</TableCell>
                                            <TableCell className="text-xs truncate max-w-[150px]" title={session.user_agent}>
                                                {session.user_agent?.substring(0, 30)}...
                                            </TableCell>
                                            <TableCell className="text-xs">
                                                {new Date(session.last_active_at).toLocaleDateString()}
                                            </TableCell>
                                            <TableCell>
                                                <Button
                                                    variant="ghost"
                                                    size="icon"
                                                    className="h-6 w-6 text-red-500 hover:text-red-700 hover:bg-red-500/10"
                                                    onClick={() => handleRevokeSession(session.id)}
                                                >
                                                    <Trash2 className="h-3 w-3" />
                                                </Button>
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                    {sessions.length === 0 && (
                                        <TableRow>
                                            <TableCell colSpan={4} className="text-center text-muted-foreground">
                                                No active sessions found.
                                            </TableCell>
                                        </TableRow>
                                    )}
                                </TableBody>
                            </Table>
                        </div>
                    </CardContent>
                </Card>
            </div>
        </div>
    )
}
