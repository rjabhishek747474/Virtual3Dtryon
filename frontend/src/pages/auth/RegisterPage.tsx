/**
 * Register Page - Merchant Registration
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { authApi } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Sparkles, Loader2 } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'

const registerSchema = z.object({
    email: z.string().email('Please enter a valid email'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password_confirm: z.string(),
    full_name: z.string().min(2, 'Full name is required'),
    business_name: z.string().min(2, 'Business name is required'),
    website: z.string().url().optional().or(z.literal('')),
}).refine((data) => data.password === data.password_confirm, {
    message: "Passwords don't match",
    path: ['password_confirm'],
})

type RegisterForm = z.infer<typeof registerSchema>

export default function RegisterPage() {
    const navigate = useNavigate()
    const { toast } = useToast()
    const [isLoading, setIsLoading] = useState(false)

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm<RegisterForm>({
        resolver: zodResolver(registerSchema),
    })

    const onSubmit = async (data: RegisterForm) => {
        setIsLoading(true)
        try {
            await authApi.merchantRegister(data)
            toast({
                title: 'Account created!',
                description: 'Please sign in with your new account.',
            })
            navigate('/login')
        } catch (error: any) {
            const errorMessage = error.response?.data?.email?.[0]
                || error.response?.data?.detail
                || 'Registration failed'
            toast({
                variant: 'destructive',
                title: 'Registration failed',
                description: errorMessage,
            })
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-background to-muted p-4">
            <Card className="w-full max-w-md">
                <CardHeader className="text-center">
                    <div className="flex justify-center mb-4">
                        <div className="h-12 w-12 rounded-xl gradient-primary flex items-center justify-center">
                            <Sparkles className="h-7 w-7 text-white" />
                        </div>
                    </div>
                    <CardTitle className="text-2xl">Create merchant account</CardTitle>
                    <CardDescription>
                        Start offering fit predictions to your customers
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                        <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-2">
                                <Label htmlFor="full_name">Your Name</Label>
                                <Input
                                    id="full_name"
                                    placeholder="John Doe"
                                    {...register('full_name')}
                                />
                                {errors.full_name && (
                                    <p className="text-sm text-destructive">{errors.full_name.message}</p>
                                )}
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="business_name">Business Name</Label>
                                <Input
                                    id="business_name"
                                    placeholder="Fashion Store"
                                    {...register('business_name')}
                                />
                                {errors.business_name && (
                                    <p className="text-sm text-destructive">{errors.business_name.message}</p>
                                )}
                            </div>
                        </div>
                        <div className="space-y-2">
                            <Label htmlFor="email">Email</Label>
                            <Input
                                id="email"
                                type="email"
                                placeholder="you@example.com"
                                {...register('email')}
                            />
                            {errors.email && (
                                <p className="text-sm text-destructive">{errors.email.message}</p>
                            )}
                        </div>
                        <div className="space-y-2">
                            <Label htmlFor="website">Website (optional)</Label>
                            <Input
                                id="website"
                                placeholder="https://yourstore.com"
                                {...register('website')}
                            />
                            {errors.website && (
                                <p className="text-sm text-destructive">{errors.website.message}</p>
                            )}
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-2">
                                <Label htmlFor="password">Password</Label>
                                <Input
                                    id="password"
                                    type="password"
                                    placeholder="••••••••"
                                    {...register('password')}
                                />
                                {errors.password && (
                                    <p className="text-sm text-destructive">{errors.password.message}</p>
                                )}
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="password_confirm">Confirm</Label>
                                <Input
                                    id="password_confirm"
                                    type="password"
                                    placeholder="••••••••"
                                    {...register('password_confirm')}
                                />
                                {errors.password_confirm && (
                                    <p className="text-sm text-destructive">{errors.password_confirm.message}</p>
                                )}
                            </div>
                        </div>
                        <Button type="submit" className="w-full" disabled={isLoading}>
                            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            Create account
                        </Button>
                    </form>
                    <div className="mt-6 text-center text-sm">
                        <span className="text-muted-foreground">Already have an account? </span>
                        <Link to="/login" className="text-primary hover:underline">
                            Sign in
                        </Link>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}
