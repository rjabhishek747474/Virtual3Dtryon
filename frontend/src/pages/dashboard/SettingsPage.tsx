/**
 * Settings Page
 */

import { useState } from 'react'
import { useAuth } from '@/lib/auth-context'
import { authApi } from '@/lib/api'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Key, Copy, RefreshCw, Check } from 'lucide-react'
import { useToast } from '@/hooks/use-toast'

export default function SettingsPage() {
    const { merchant } = useAuth()
    const { toast } = useToast()
    const [apiKey, setApiKey] = useState(merchant?.api_key || '')
    const [isRegenerating, setIsRegenerating] = useState(false)
    const [copied, setCopied] = useState(false)

    const handleCopyApiKey = async () => {
        await navigator.clipboard.writeText(apiKey)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
        toast({
            title: 'Copied!',
            description: 'API key copied to clipboard.',
        })
    }

    const handleRegenerateKey = async () => {
        setIsRegenerating(true)
        try {
            const response = await authApi.regenerateApiKey()
            setApiKey(response.data.api_key)
            toast({
                title: 'API key regenerated',
                description: 'Your new API key is ready. Make sure to update your integrations.',
            })
        } catch (error) {
            toast({
                variant: 'destructive',
                title: 'Failed to regenerate',
                description: 'Please try again.',
            })
        } finally {
            setIsRegenerating(false)
        }
    }

    return (
        <div className="space-y-6 max-w-2xl">
            {/* Header */}
            <div>
                <h1 className="text-3xl font-bold">Settings</h1>
                <p className="text-muted-foreground">
                    Manage your account and API settings
                </p>
            </div>

            {/* API Settings */}
            <Card>
                <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                        <Key className="h-5 w-5" />
                        API Access
                    </CardTitle>
                    <CardDescription>
                        Use this API key to integrate MatchFashion into your website
                    </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                    <div className="space-y-2">
                        <Label>API Key</Label>
                        <div className="flex gap-2">
                            <Input
                                type="text"
                                value={apiKey}
                                readOnly
                                className="font-mono text-sm"
                            />
                            <Button
                                variant="outline"
                                size="icon"
                                onClick={handleCopyApiKey}
                            >
                                {copied ? (
                                    <Check className="h-4 w-4 text-green-500" />
                                ) : (
                                    <Copy className="h-4 w-4" />
                                )}
                            </Button>
                        </div>
                    </div>
                    <Button
                        variant="outline"
                        onClick={handleRegenerateKey}
                        disabled={isRegenerating}
                    >
                        <RefreshCw className={`h-4 w-4 mr-2 ${isRegenerating ? 'animate-spin' : ''}`} />
                        Regenerate Key
                    </Button>
                </CardContent>
            </Card>

            {/* Widget Integration */}
            <Card>
                <CardHeader>
                    <CardTitle>Widget Integration</CardTitle>
                    <CardDescription>
                        Add this code snippet to your product pages
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    <div className="bg-muted rounded-lg p-4 font-mono text-sm overflow-x-auto">
                        <pre>{`<!-- MatchFashion Widget -->
<script src="https://widget.matchfashion.com/v1/widget.js"></script>
<script>
  MatchFashion.init({
    apiKey: '${apiKey.slice(0, 8)}...${apiKey.slice(-4)}',
    productId: 'YOUR_PRODUCT_ID'
  });
</script>`}</pre>
                    </div>
                    <p className="text-sm text-muted-foreground mt-4">
                        Replace <code className="bg-muted px-1 rounded">YOUR_PRODUCT_ID</code> with your actual product ID.
                    </p>
                </CardContent>
            </Card>

            {/* Account Info */}
            <Card>
                <CardHeader>
                    <CardTitle>Account Information</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                    <div className="grid gap-4 sm:grid-cols-2">
                        <div className="space-y-2">
                            <Label>Business Name</Label>
                            <Input value={merchant?.business_name || ''} readOnly />
                        </div>
                        <div className="space-y-2">
                            <Label>Email</Label>
                            <Input value={merchant?.user?.email || ''} readOnly />
                        </div>
                        <div className="space-y-2">
                            <Label>Website</Label>
                            <Input value={merchant?.website || 'Not set'} readOnly />
                        </div>
                        <div className="space-y-2">
                            <Label>Status</Label>
                            <Input
                                value={merchant?.is_active ? 'Active' : 'Inactive'}
                                readOnly
                                className={merchant?.is_active ? 'text-green-600' : 'text-red-600'}
                            />
                        </div>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}
