import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { useAuth } from "@/lib/hooks/use-auth"
import { api } from "@/lib/api"
import { Loader2 } from "lucide-react"

export default function LoginPage() {
    const [email, setEmail] = useState("")
    const [password, setPassword] = useState("")
    const [isLoading, setIsLoading] = useState(false)
    const [error, setError] = useState("")
    const navigate = useNavigate()
    const { login } = useAuth()

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setIsLoading(true)
        setError("")

        try {
            // First get the token
            const formData = new FormData()
            formData.append("username", email)
            formData.append("password", password)

            // Backend expects OAuth2 password flow format
            const tokenResponse = await api.post("/auth/token", {
                email,
                password
            }) // Changed to JSON as per router code: login_access_token(login_data: LoginRequest...)

            const { access_token } = tokenResponse.data

            // Decode token to get user info (or fetch unrelated)
            // For now, let's mock user object or fetch /users/me if available
            // Assuming we just store token and redirect

            // Ideally fetch user profile here
            // const userResponse = await api.get("/users/me", { headers: { Authorization: `Bearer ${access_token}` }})

            login({ id: "1", email, is_superuser: false }, access_token) // Placeholder user
            navigate("/")
        } catch (err: any) {
            setError(err.response?.data?.detail || "Failed to login")
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <div className="flex items-center justify-center min-h-screen bg-background p-4">
            <Card className="w-full max-w-md border-zinc-800 bg-black/40 backdrop-blur-xl">
                <CardHeader className="space-y-1">
                    <CardTitle className="text-2xl font-bold tracking-tight text-white">Project Nook</CardTitle>
                    <CardDescription className="text-zinc-400">
                        Enter your credentials to access your vault.
                    </CardDescription>
                </CardHeader>
                <form onSubmit={handleSubmit}>
                    <CardContent className="space-y-4">
                        {error && (
                            <div className="p-3 text-sm text-red-500 bg-red-500/10 rounded-md border border-red-500/20">
                                {error}
                            </div>
                        )}
                        <div className="space-y-2">
                            <Label htmlFor="email">Email</Label>
                            <Input
                                id="email"
                                type="email"
                                placeholder="name@example.com"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                                className="bg-zinc-900/50 border-zinc-800 focus:ring-zinc-700"
                            />
                        </div>
                        <div className="space-y-2">
                            <Label htmlFor="password">Password</Label>
                            <Input
                                id="password"
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                                className="bg-zinc-900/50 border-zinc-800 focus:ring-zinc-700"
                            />
                        </div>
                    </CardContent>
                    <CardFooter>
                        <Button type="submit" className="w-full bg-white text-black hover:bg-zinc-200" disabled={isLoading}>
                            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            Sign In
                        </Button>
                    </CardFooter>
                </form>
            </Card>
        </div>
    )
}
