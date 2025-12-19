/**
 * Widget Demo Page
 * Showcases the MatchFashion try-on widget functionality
 * Features: Product URL input, Image upload, 3D Avatar viewer
 */

import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { productApi, tryonApi, TryOn, Product } from '@/lib/api'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import ImageUpload from '@/components/ImageUpload'
import Avatar3DViewer from '@/components/Avatar3DViewer'
import {
    Sparkles,
    ArrowLeft,
    Loader2,
    CheckCircle,
    AlertCircle,
    ArrowUp,
    ArrowDown,
    XCircle,
    Ruler,
    ShoppingBag,
    Link as LinkIcon,
    User,
    Boxes,
    RefreshCw,
} from 'lucide-react'
import { cn, getFitScoreColor } from '@/lib/utils'

// Available sizes for demo
const AVAILABLE_SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL']

interface Measurements {
    [key: string]: number
    height_cm: number
    chest_cm: number
    waist_cm: number
    hip_cm: number
}

export default function WidgetDemo() {
    const [selectedProduct, setSelectedProduct] = useState<Product | null>(null)
    const [products, setProducts] = useState<Product[]>([])
    const [selectedSize, setSelectedSize] = useState('')
    const [measurements, setMeasurements] = useState<Measurements>({
        height_cm: 170,
        chest_cm: 96,
        waist_cm: 80,
        hip_cm: 98,
    })
    const [isLoading, setIsLoading] = useState(false)
    const [isLoadingProducts, setIsLoadingProducts] = useState(true)
    const [result, setResult] = useState<TryOn | null>(null)
    const [error, setError] = useState('')

    // New state for enhanced features
    const [productUrl, setProductUrl] = useState('')
    const [isFetchingUrl, setIsFetchingUrl] = useState(false)
    const [uploadedImage, setUploadedImage] = useState<string | null>(null)
    const [isGeneratingAvatar, setIsGeneratingAvatar] = useState(false)
    const [avatarGenerated, setAvatarGenerated] = useState(false)

    // Load products on mount
    useEffect(() => {
        loadProducts()
    }, [])

    const loadProducts = async () => {
        setIsLoadingProducts(true)
        try {
            const response = await productApi.list()
            const activeProducts = response.data.results.filter(p => p.is_active && p.widget_enabled)
            setProducts(activeProducts)
            if (activeProducts.length > 0) {
                setSelectedProduct(activeProducts[0])
            }
        } catch (err) {
            console.error('Failed to load products:', err)
            // Use mock product for demo
            setProducts([])
        } finally {
            setIsLoadingProducts(false)
        }
    }

    const handleMeasurementChange = (key: keyof Measurements, value: string) => {
        const numValue = parseInt(value) || 0
        setMeasurements(prev => ({ ...prev, [key]: numValue }))
    }

    const handleFetchProductUrl = async () => {
        if (!productUrl.trim()) {
            setError('Please enter a product URL')
            return
        }

        setIsFetchingUrl(true)
        setError('')

        // Simulate fetching product from URL (in production, this would call a backend API)
        try {
            await new Promise(resolve => setTimeout(resolve, 1500))

            // Create a mock product from URL
            const mockProduct: Product = {
                id: 'url-product-' + Date.now(),
                sku: 'URL-001',
                title: 'Product from URL',
                brand: 'External Brand',
                category: 'apparel',
                description: 'Product fetched from external URL',
                images: ['https://placehold.co/400x600/7c3aed/fff?text=Product'],
                sizes: [
                    { id: '1', size_label: 'S', chest_cm: 92, shoulder_cm: 42, waist_cm: 76, stretch_factor: 1, in_stock: true },
                    { id: '2', size_label: 'M', chest_cm: 96, shoulder_cm: 44, waist_cm: 80, stretch_factor: 1, in_stock: true },
                    { id: '3', size_label: 'L', chest_cm: 100, shoulder_cm: 46, waist_cm: 84, stretch_factor: 1, in_stock: true },
                ],
                is_active: true,
                widget_enabled: true,
                created_at: new Date().toISOString(),
            }

            setSelectedProduct(mockProduct)
            setProducts(prev => [mockProduct, ...prev])
        } catch (err) {
            setError('Failed to fetch product from URL')
        } finally {
            setIsFetchingUrl(false)
        }
    }

    const handleGenerateAvatar = async () => {
        if (!uploadedImage) {
            setError('Please upload your photo first')
            return
        }

        setIsGeneratingAvatar(true)
        setError('')

        try {
            // Simulate avatar generation (in production, this calls the image-tryon microservice)
            await new Promise(resolve => setTimeout(resolve, 3000))
            setAvatarGenerated(true)
        } catch (err) {
            setError('Avatar generation failed')
        } finally {
            setIsGeneratingAvatar(false)
        }
    }

    const handleTryOn = async () => {
        if (!selectedProduct || !selectedSize) {
            setError('Please select a product and size')
            return
        }

        setIsLoading(true)
        setError('')
        setResult(null)

        try {
            const response = await tryonApi.create({
                product_id: selectedProduct.id,
                requested_size: selectedSize,
                measurements: measurements as Record<string, number>,
            })
            setResult(response.data)
        } catch (err: any) {
            console.error('Try-on failed:', err)
            setError(err.response?.data?.error || 'Try-on request failed. Please try again.')
        } finally {
            setIsLoading(false)
        }
    }

    const getVerdictIcon = (verdict: string) => {
        switch (verdict) {
            case 'buy':
                return <CheckCircle className="h-6 w-6 text-green-500" />
            case 'size_up':
                return <ArrowUp className="h-6 w-6 text-yellow-500" />
            case 'size_down':
                return <ArrowDown className="h-6 w-6 text-orange-500" />
            case 'skip':
                return <XCircle className="h-6 w-6 text-red-500" />
            default:
                return <AlertCircle className="h-6 w-6 text-gray-500" />
        }
    }

    const getVerdictText = (verdict: string) => {
        switch (verdict) {
            case 'buy':
                return 'Perfect fit! Go ahead and buy.'
            case 'size_up':
                return 'Consider sizing up for a better fit.'
            case 'size_down':
                return 'Consider sizing down for a better fit.'
            case 'skip':
                return 'This item may not be the best fit for your measurements.'
            default:
                return 'Unable to determine fit recommendation.'
        }
    }

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
            {/* Header */}
            <header className="border-b border-white/10 backdrop-blur-sm bg-black/20">
                <div className="container mx-auto px-4 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="h-10 w-10 rounded-xl gradient-primary flex items-center justify-center">
                            <Sparkles className="h-6 w-6 text-white" />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold text-white">MatchFashion</h1>
                            <p className="text-xs text-white/60">Virtual Try-On Demo</p>
                        </div>
                    </div>
                    <Link to="/dashboard">
                        <Button variant="ghost" size="sm" className="text-white/80 hover:text-white hover:bg-white/10">
                            <ArrowLeft className="h-4 w-4 mr-2" />
                            Back to Dashboard
                        </Button>
                    </Link>
                </div>
            </header>

            {/* Main Content */}
            <main className="container mx-auto px-4 py-8">
                <div className="max-w-6xl mx-auto">
                    {/* Title */}
                    <div className="text-center mb-8">
                        <h2 className="text-3xl font-bold text-white mb-2">Try Before You Buy</h2>
                        <p className="text-white/60 max-w-xl mx-auto">
                            Upload your photo, enter measurements, and see how clothes fit on your personalized 3D avatar.
                        </p>
                    </div>

                    <div className="grid lg:grid-cols-3 gap-6">
                        {/* Left Column: Product & URL */}
                        <div className="space-y-6">
                            {/* Product URL Input - NEW */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white flex items-center gap-2 text-base">
                                        <LinkIcon className="h-4 w-4" />
                                        Product URL
                                    </CardTitle>
                                    <CardDescription className="text-white/50 text-sm">
                                        Paste a product link to try it on
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <div className="flex gap-2">
                                        <Input
                                            type="url"
                                            placeholder="https://store.com/product..."
                                            value={productUrl}
                                            onChange={(e) => setProductUrl(e.target.value)}
                                            className="bg-white/10 border-white/20 text-white placeholder:text-white/40"
                                        />
                                        <Button
                                            onClick={handleFetchProductUrl}
                                            disabled={isFetchingUrl}
                                            size="sm"
                                            className="shrink-0 bg-purple-600 hover:bg-purple-700"
                                        >
                                            {isFetchingUrl ? (
                                                <Loader2 className="h-4 w-4 animate-spin" />
                                            ) : (
                                                <RefreshCw className="h-4 w-4" />
                                            )}
                                        </Button>
                                    </div>
                                </CardContent>
                            </Card>

                            {/* Product Selection */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white flex items-center gap-2 text-base">
                                        <ShoppingBag className="h-4 w-4" />
                                        Select Product
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    {isLoadingProducts ? (
                                        <div className="flex items-center justify-center py-6">
                                            <Loader2 className="h-5 w-5 animate-spin text-white/60" />
                                        </div>
                                    ) : products.length > 0 ? (
                                        <div className="space-y-2 max-h-48 overflow-y-auto">
                                            {products.slice(0, 5).map((product) => (
                                                <button
                                                    key={product.id}
                                                    onClick={() => setSelectedProduct(product)}
                                                    className={cn(
                                                        "w-full p-2.5 rounded-lg border text-left transition-all text-sm",
                                                        selectedProduct?.id === product.id
                                                            ? "border-purple-500 bg-purple-500/20 text-white"
                                                            : "border-white/10 bg-white/5 text-white/80 hover:border-white/30"
                                                    )}
                                                >
                                                    <div className="font-medium truncate">{product.title}</div>
                                                    <div className="text-xs text-white/50">{product.brand} • {product.category}</div>
                                                </button>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="text-center py-4">
                                            <p className="text-white/60 text-sm mb-2">No products available</p>
                                            <div className="p-2.5 rounded-lg border border-purple-500 bg-purple-500/20">
                                                <div className="font-medium text-white text-sm">Demo T-Shirt</div>
                                                <div className="text-xs text-white/50">MatchFashion • Apparel</div>
                                            </div>
                                        </div>
                                    )}
                                </CardContent>
                            </Card>

                            {/* Size Selection */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white text-base">Select Size</CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <div className="flex flex-wrap gap-2">
                                        {AVAILABLE_SIZES.map((size) => (
                                            <button
                                                key={size}
                                                onClick={() => setSelectedSize(size)}
                                                className={cn(
                                                    "px-3 py-1.5 rounded-lg font-medium transition-all text-sm",
                                                    selectedSize === size
                                                        ? "bg-purple-500 text-white"
                                                        : "bg-white/10 text-white/70 hover:bg-white/20 hover:text-white"
                                                )}
                                            >
                                                {size}
                                            </button>
                                        ))}
                                    </div>
                                </CardContent>
                            </Card>
                        </div>

                        {/* Middle Column: Photo & Measurements */}
                        <div className="space-y-6">
                            {/* Image Upload - NEW */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white flex items-center gap-2 text-base">
                                        <User className="h-4 w-4" />
                                        Your Photo
                                    </CardTitle>
                                    <CardDescription className="text-white/50 text-sm">
                                        Upload a front-facing photo for avatar
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ImageUpload
                                        onImageSelect={setUploadedImage}
                                        currentImage={uploadedImage}
                                        label=""
                                        description="Drop photo here"
                                        maxSizeMB={5}
                                    />
                                </CardContent>
                            </Card>

                            {/* Measurements Form */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white flex items-center gap-2 text-base">
                                        <Ruler className="h-4 w-4" />
                                        Body Measurements
                                    </CardTitle>
                                    <CardDescription className="text-white/50 text-sm">
                                        Enter measurements in centimeters
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="space-y-1">
                                            <Label className="text-white/80 text-xs">Height (cm)</Label>
                                            <Input
                                                type="number"
                                                value={measurements.height_cm}
                                                onChange={(e) => handleMeasurementChange('height_cm', e.target.value)}
                                                className="bg-white/10 border-white/20 text-white h-9"
                                                min={100}
                                                max={250}
                                            />
                                        </div>
                                        <div className="space-y-1">
                                            <Label className="text-white/80 text-xs">Chest (cm)</Label>
                                            <Input
                                                type="number"
                                                value={measurements.chest_cm}
                                                onChange={(e) => handleMeasurementChange('chest_cm', e.target.value)}
                                                className="bg-white/10 border-white/20 text-white h-9"
                                                min={60}
                                                max={200}
                                            />
                                        </div>
                                        <div className="space-y-1">
                                            <Label className="text-white/80 text-xs">Waist (cm)</Label>
                                            <Input
                                                type="number"
                                                value={measurements.waist_cm}
                                                onChange={(e) => handleMeasurementChange('waist_cm', e.target.value)}
                                                className="bg-white/10 border-white/20 text-white h-9"
                                                min={50}
                                                max={200}
                                            />
                                        </div>
                                        <div className="space-y-1">
                                            <Label className="text-white/80 text-xs">Hip (cm)</Label>
                                            <Input
                                                type="number"
                                                value={measurements.hip_cm}
                                                onChange={(e) => handleMeasurementChange('hip_cm', e.target.value)}
                                                className="bg-white/10 border-white/20 text-white h-9"
                                                min={60}
                                                max={200}
                                            />
                                        </div>
                                    </div>
                                </CardContent>
                            </Card>

                            {/* Action Buttons */}
                            <div className="space-y-3">
                                {uploadedImage && !avatarGenerated && (
                                    <Button
                                        onClick={handleGenerateAvatar}
                                        disabled={isGeneratingAvatar}
                                        className="w-full h-10 bg-emerald-600 hover:bg-emerald-700"
                                    >
                                        {isGeneratingAvatar ? (
                                            <>
                                                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                                Generating Avatar...
                                            </>
                                        ) : (
                                            <>
                                                <Boxes className="h-4 w-4 mr-2" />
                                                Generate 3D Avatar
                                            </>
                                        )}
                                    </Button>
                                )}

                                <Button
                                    onClick={handleTryOn}
                                    disabled={isLoading || !selectedSize}
                                    className="w-full h-10 gradient-primary hover:opacity-90"
                                >
                                    {isLoading ? (
                                        <>
                                            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                            Analyzing Fit...
                                        </>
                                    ) : (
                                        <>
                                            <Sparkles className="h-4 w-4 mr-2" />
                                            Try It On
                                        </>
                                    )}
                                </Button>
                            </div>

                            {error && (
                                <div className="p-3 rounded-lg bg-red-500/20 border border-red-500/30 text-red-300 text-sm">
                                    <div className="flex items-center gap-2">
                                        <AlertCircle className="h-4 w-4 shrink-0" />
                                        {error}
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Right Column: 3D Avatar & Results */}
                        <div className="space-y-6">
                            {/* 3D Avatar Viewer - NEW */}
                            <Card className="bg-white/5 border-white/10 backdrop-blur overflow-hidden">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-white flex items-center gap-2 text-base">
                                        <Boxes className="h-4 w-4" />
                                        3D Avatar Preview
                                    </CardTitle>
                                    <CardDescription className="text-white/50 text-sm">
                                        Rotate and zoom to view from all angles
                                    </CardDescription>
                                </CardHeader>
                                <CardContent className="p-0">
                                    <Avatar3DViewer
                                        userImage={uploadedImage}
                                        measurements={measurements}
                                        isGenerating={isGeneratingAvatar}
                                        className="border-t border-white/10"
                                    />
                                </CardContent>
                            </Card>

                            {/* Fit Analysis Results */}
                            {result && (
                                <Card className="bg-white/5 border-white/10 backdrop-blur">
                                    <CardHeader className="pb-3">
                                        <CardTitle className="text-white text-base">Fit Analysis</CardTitle>
                                    </CardHeader>
                                    <CardContent className="space-y-4">
                                        {/* Verdict */}
                                        <div className="text-center p-4 rounded-xl bg-white/5">
                                            <div className="flex justify-center mb-2">
                                                <div className={cn(
                                                    "h-12 w-12 rounded-full flex items-center justify-center",
                                                    result.verdict === 'buy' ? 'bg-green-500/20' :
                                                        result.verdict === 'skip' ? 'bg-red-500/20' : 'bg-yellow-500/20'
                                                )}>
                                                    {getVerdictIcon(result.verdict || '')}
                                                </div>
                                            </div>
                                            <h3 className="text-lg font-bold text-white capitalize">
                                                {result.verdict?.replace('_', ' ') || 'Processing'}
                                            </h3>
                                            <p className="text-white/60 text-sm">{getVerdictText(result.verdict || '')}</p>
                                        </div>

                                        {/* Fit Score */}
                                        <div className="p-3 rounded-lg bg-white/5">
                                            <div className="flex items-center justify-between mb-2">
                                                <span className="text-white/70 text-sm">Fit Score</span>
                                                <span className={cn("text-xl font-bold", getFitScoreColor(result.fit_score || 0))}>
                                                    {result.fit_score || 0}%
                                                </span>
                                            </div>
                                            <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                                                <div
                                                    className={cn(
                                                        "h-full rounded-full transition-all",
                                                        (result.fit_score || 0) >= 80 ? 'bg-green-500' :
                                                            (result.fit_score || 0) >= 60 ? 'bg-yellow-500' : 'bg-red-500'
                                                    )}
                                                    style={{ width: `${result.fit_score || 0}%` }}
                                                />
                                            </div>
                                        </div>

                                        {/* Sizes */}
                                        <div className="grid grid-cols-2 gap-3">
                                            <div className="p-3 rounded-lg bg-white/5 text-center">
                                                <div className="text-white/50 text-xs mb-1">Selected</div>
                                                <div className="text-lg font-bold text-white">{result.requested_size}</div>
                                            </div>
                                            <div className="p-3 rounded-lg bg-purple-500/20 text-center">
                                                <div className="text-purple-300 text-xs mb-1">Recommended</div>
                                                <div className="text-lg font-bold text-purple-100">
                                                    {result.recommended_size || result.requested_size}
                                                </div>
                                            </div>
                                        </div>

                                        {/* Processing Time */}
                                        {result.processing_time_ms && (
                                            <div className="text-center text-white/40 text-xs">
                                                Analyzed in {(result.processing_time_ms / 1000).toFixed(2)}s
                                            </div>
                                        )}
                                    </CardContent>
                                </Card>
                            )}
                        </div>
                    </div>
                </div>
            </main>
        </div>
    )
}
