/**
 * Dashboard Overview Page
 */

import { useEffect, useState } from 'react'
import { dashboardApi, DashboardMetrics } from '@/lib/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import {
    Sparkles,
    TrendingUp,
    Package,
    Clock,
    Download,
    RefreshCw,
} from 'lucide-react'
import { cn, formatNumber, getFitScoreColor } from '@/lib/utils'
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
} from 'recharts'

export default function OverviewPage() {
    const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [days, setDays] = useState(30)

    useEffect(() => {
        loadMetrics()
    }, [days])

    const loadMetrics = async () => {
        setIsLoading(true)
        try {
            const response = await dashboardApi.getOverview(days)
            setMetrics(response.data)
        } catch (error) {
            console.error('Failed to load metrics:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const handleExport = async () => {
        try {
            const response = await dashboardApi.exportTryons(days)
            const url = window.URL.createObjectURL(new Blob([response.data]))
            const link = document.createElement('a')
            link.href = url
            link.setAttribute('download', `tryons_export_${new Date().toISOString().split('T')[0]}.csv`)
            document.body.appendChild(link)
            link.click()
            link.remove()
        } catch (error) {
            console.error('Export failed:', error)
        }
    }

    if (isLoading && !metrics) {
        return (
            <div className="flex items-center justify-center h-64">
                <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
        )
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold">Dashboard</h1>
                    <p className="text-muted-foreground">
                        Overview of your try-on performance
                    </p>
                </div>
                <div className="flex items-center gap-2">
                    <select
                        value={days}
                        onChange={(e) => setDays(Number(e.target.value))}
                        className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                    >
                        <option value={7}>Last 7 days</option>
                        <option value={30}>Last 30 days</option>
                        <option value={90}>Last 90 days</option>
                    </select>
                    <Button variant="outline" size="sm" onClick={handleExport}>
                        <Download className="h-4 w-4 mr-2" />
                        Export
                    </Button>
                    <Button variant="outline" size="sm" onClick={loadMetrics}>
                        <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
                    </Button>
                </div>
            </div>

            {/* KPI Cards */}
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                    <CardHeader className="flex flex-row items-center justify-between pb-2">
                        <CardTitle className="text-sm font-medium">Total Try-Ons</CardTitle>
                        <Sparkles className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">
                            {formatNumber(metrics?.metrics.total_tryons || 0)}
                        </div>
                        <p className="text-xs text-muted-foreground">
                            {metrics?.metrics.completed_tryons || 0} completed
                        </p>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader className="flex flex-row items-center justify-between pb-2">
                        <CardTitle className="text-sm font-medium">Avg Fit Score</CardTitle>
                        <TrendingUp className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                        <div className={cn("text-2xl font-bold", getFitScoreColor(metrics?.metrics.avg_fit_score || 0))}>
                            {metrics?.metrics.avg_fit_score?.toFixed(1) || 0}
                        </div>
                        <p className="text-xs text-muted-foreground">
                            Out of 100
                        </p>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader className="flex flex-row items-center justify-between pb-2">
                        <CardTitle className="text-sm font-medium">Products</CardTitle>
                        <Package className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">
                            {metrics?.products.total || 0}
                        </div>
                        <p className="text-xs text-muted-foreground">
                            {metrics?.products.widget_enabled || 0} with widget enabled
                        </p>
                    </CardContent>
                </Card>

                <Card>
                    <CardHeader className="flex flex-row items-center justify-between pb-2">
                        <CardTitle className="text-sm font-medium">Avg Processing</CardTitle>
                        <Clock className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                        <div className="text-2xl font-bold">
                            {((metrics?.metrics.avg_processing_time_ms || 0) / 1000).toFixed(1)}s
                        </div>
                        <p className="text-xs text-muted-foreground">
                            Per try-on
                        </p>
                    </CardContent>
                </Card>
            </div>

            {/* Charts Row */}
            <div className="grid gap-4 lg:grid-cols-2">
                {/* Daily Try-Ons Chart */}
                <Card>
                    <CardHeader>
                        <CardTitle>Daily Try-Ons</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="h-[300px]">
                            <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={metrics?.daily_tryons || []}>
                                    <CartesianGrid strokeDasharray="3 3" />
                                    <XAxis
                                        dataKey="date"
                                        tickFormatter={(value) => new Date(value).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })}
                                    />
                                    <YAxis />
                                    <Tooltip
                                        labelFormatter={(value) => new Date(value).toLocaleDateString('en-IN', { month: 'long', day: 'numeric' })}
                                    />
                                    <Line
                                        type="monotone"
                                        dataKey="count"
                                        stroke="hsl(262, 83%, 58%)"
                                        strokeWidth={2}
                                        dot={false}
                                    />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </CardContent>
                </Card>

                {/* Verdict Distribution */}
                <Card>
                    <CardHeader>
                        <CardTitle>Verdict Distribution</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            {[
                                { key: 'buy', label: 'Buy', color: 'bg-green-500' },
                                { key: 'size_up', label: 'Size Up', color: 'bg-yellow-500' },
                                { key: 'size_down', label: 'Size Down', color: 'bg-orange-500' },
                                { key: 'skip', label: 'Skip', color: 'bg-red-500' },
                            ].map((item) => {
                                const count = metrics?.verdicts[item.key as keyof typeof metrics.verdicts] || 0
                                const total = Object.values(metrics?.verdicts || {}).reduce((a, b) => a + b, 0) || 1
                                const percentage = (count / total) * 100

                                return (
                                    <div key={item.key} className="space-y-2">
                                        <div className="flex items-center justify-between">
                                            <span className="text-sm font-medium">{item.label}</span>
                                            <span className="text-sm text-muted-foreground">
                                                {count} ({percentage.toFixed(1)}%)
                                            </span>
                                        </div>
                                        <div className="h-2 rounded-full bg-muted overflow-hidden">
                                            <div
                                                className={cn("h-full rounded-full", item.color)}
                                                style={{ width: `${percentage}%` }}
                                            />
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                    </CardContent>
                </Card>
            </div>
        </div>
    )
}
