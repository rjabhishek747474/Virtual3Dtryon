/**
 * Try-Ons Page
 */

import { useEffect, useState } from 'react'
import { tryonApi, TryOn } from '@/lib/api'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
    Search,
    RefreshCw,
    Sparkles,
    ChevronDown,
} from 'lucide-react'
import { cn, formatDateTime, getStatusColor, getFitScoreColor } from '@/lib/utils'

export default function TryOnsPage() {
    const [tryons, setTryons] = useState<TryOn[]>([])
    const [isLoading, setIsLoading] = useState(true)
    const [searchQuery, setSearchQuery] = useState('')
    const [selectedTryon, setSelectedTryon] = useState<TryOn | null>(null)

    useEffect(() => {
        loadTryons()
    }, [])

    const loadTryons = async () => {
        setIsLoading(true)
        try {
            const response = await tryonApi.merchantList()
            setTryons(response.data.results || [])
        } catch (error) {
            console.error('Failed to load try-ons:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const filteredTryons = tryons.filter(t =>
        t.product_title?.toLowerCase().includes(searchQuery.toLowerCase())
    )

    const getVerdictLabel = (verdict?: string) => {
        switch (verdict) {
            case 'buy': return 'Buy'
            case 'size_up': return 'Size Up'
            case 'size_down': return 'Size Down'
            case 'skip': return 'Skip'
            default: return '-'
        }
    }

    const getVerdictColor = (verdict?: string) => {
        switch (verdict) {
            case 'buy': return 'bg-green-100 text-green-800'
            case 'size_up':
            case 'size_down': return 'bg-yellow-100 text-yellow-800'
            case 'skip': return 'bg-red-100 text-red-800'
            default: return 'bg-gray-100 text-gray-800'
        }
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold">Try-Ons</h1>
                    <p className="text-muted-foreground">
                        View all try-on sessions for your products
                    </p>
                </div>
            </div>

            {/* Search */}
            <div className="flex items-center gap-4">
                <div className="relative flex-1 max-w-sm">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                        placeholder="Search by product..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-10"
                    />
                </div>
                <Button variant="outline" size="icon" onClick={loadTryons}>
                    <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
                </Button>
            </div>

            {/* Try-Ons Table */}
            {isLoading && tryons.length === 0 ? (
                <div className="flex items-center justify-center h-64">
                    <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
            ) : filteredTryons.length === 0 ? (
                <Card>
                    <CardContent className="flex flex-col items-center justify-center h-64">
                        <Sparkles className="h-12 w-12 text-muted-foreground mb-4" />
                        <p className="text-lg font-medium">No try-ons yet</p>
                        <p className="text-muted-foreground">Try-ons will appear here when customers use your widget</p>
                    </CardContent>
                </Card>
            ) : (
                <Card>
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b bg-muted/50">
                                    <th className="px-4 py-3 text-left text-sm font-medium">Product</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Size Requested</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Recommended</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Fit Score</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Verdict</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Status</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium">Date</th>
                                    <th className="px-4 py-3 text-left text-sm font-medium"></th>
                                </tr>
                            </thead>
                            <tbody>
                                {filteredTryons.map((tryon) => (
                                    <tr
                                        key={tryon.id}
                                        className="border-b hover:bg-muted/30 cursor-pointer"
                                        onClick={() => setSelectedTryon(selectedTryon?.id === tryon.id ? null : tryon)}
                                    >
                                        <td className="px-4 py-3">
                                            <div className="flex items-center gap-3">
                                                {tryon.preview_url ? (
                                                    <img
                                                        src={tryon.preview_url}
                                                        alt=""
                                                        className="h-10 w-10 rounded object-cover"
                                                    />
                                                ) : (
                                                    <div className="h-10 w-10 rounded bg-muted flex items-center justify-center">
                                                        <Sparkles className="h-4 w-4 text-muted-foreground" />
                                                    </div>
                                                )}
                                                <span className="font-medium">{tryon.product_title}</span>
                                            </div>
                                        </td>
                                        <td className="px-4 py-3 text-sm">{tryon.requested_size}</td>
                                        <td className="px-4 py-3 text-sm font-medium">{tryon.recommended_size || '-'}</td>
                                        <td className="px-4 py-3">
                                            <span className={cn("text-sm font-bold", getFitScoreColor(tryon.fit_score || 0))}>
                                                {tryon.fit_score ?? '-'}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3">
                                            <span className={cn("px-2 py-1 rounded-full text-xs font-medium", getVerdictColor(tryon.verdict))}>
                                                {getVerdictLabel(tryon.verdict)}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3">
                                            <span className={cn("px-2 py-1 rounded-full text-xs font-medium", getStatusColor(tryon.status))}>
                                                {tryon.status}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3 text-sm text-muted-foreground">
                                            {formatDateTime(tryon.created_at)}
                                        </td>
                                        <td className="px-4 py-3">
                                            <ChevronDown className={cn(
                                                "h-4 w-4 text-muted-foreground transition-transform",
                                                selectedTryon?.id === tryon.id && "rotate-180"
                                            )} />
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </Card>
            )}

            {/* Detail Panel */}
            {selectedTryon && (
                <Card>
                    <CardContent className="p-6">
                        <h3 className="font-semibold mb-4">Try-On Details</h3>
                        <div className="grid gap-4 md:grid-cols-2">
                            <div>
                                <p className="text-sm text-muted-foreground">Explanation</p>
                                <p className="mt-1">{selectedTryon.explanation || 'No explanation available'}</p>
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Warnings</p>
                                {selectedTryon.warnings?.length > 0 ? (
                                    <ul className="mt-1 list-disc list-inside">
                                        {selectedTryon.warnings.map((w, i) => (
                                            <li key={i} className="text-sm">{w}</li>
                                        ))}
                                    </ul>
                                ) : (
                                    <p className="mt-1 text-sm">No warnings</p>
                                )}
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Measurements</p>
                                <div className="mt-1 text-sm">
                                    {Object.entries(selectedTryon.measurements || {}).map(([key, value]) => (
                                        <span key={key} className="mr-3">
                                            {key.replace('_cm', '')}: {value}cm
                                        </span>
                                    ))}
                                </div>
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Processing Time</p>
                                <p className="mt-1">{selectedTryon.processing_time_ms}ms</p>
                            </div>
                        </div>
                    </CardContent>
                </Card>
            )}
        </div>
    )
}
