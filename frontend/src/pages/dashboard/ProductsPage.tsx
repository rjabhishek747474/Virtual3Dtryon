/**
 * Products Page
 */

import { useEffect, useState } from 'react'
import { productApi, Product } from '@/lib/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from '@/components/ui/dialog'
import {
    Plus,
    Search,
    ToggleLeft,
    ToggleRight,
    Package,
    RefreshCw,
} from 'lucide-react'
import { cn, formatDate } from '@/lib/utils'
import { useToast } from '@/hooks/use-toast'

export default function ProductsPage() {
    const [products, setProducts] = useState<Product[]>([])
    const [isLoading, setIsLoading] = useState(true)
    const [searchQuery, setSearchQuery] = useState('')
    const [isAddDialogOpen, setIsAddDialogOpen] = useState(false)
    const { toast } = useToast()

    useEffect(() => {
        loadProducts()
    }, [])

    const loadProducts = async () => {
        setIsLoading(true)
        try {
            const response = await productApi.list()
            setProducts(response.data.results || [])
        } catch (error) {
            console.error('Failed to load products:', error)
        } finally {
            setIsLoading(false)
        }
    }

    const toggleWidget = async (productId: string) => {
        try {
            const response = await productApi.toggleWidget(productId)
            setProducts(products.map(p =>
                p.id === productId ? { ...p, widget_enabled: response.data.widget_enabled } : p
            ))
            toast({
                title: response.data.widget_enabled ? 'Widget enabled' : 'Widget disabled',
                description: `Try-on widget has been ${response.data.widget_enabled ? 'enabled' : 'disabled'} for this product.`,
            })
        } catch (error) {
            toast({
                variant: 'destructive',
                title: 'Failed to toggle widget',
                description: 'Please try again.',
            })
        }
    }

    const filteredProducts = products.filter(p =>
        p.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        p.sku.toLowerCase().includes(searchQuery.toLowerCase())
    )

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold">Products</h1>
                    <p className="text-muted-foreground">
                        Manage your products and size charts
                    </p>
                </div>
                <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
                    <DialogTrigger asChild>
                        <Button>
                            <Plus className="h-4 w-4 mr-2" />
                            Add Product
                        </Button>
                    </DialogTrigger>
                    <DialogContent className="max-w-2xl">
                        <DialogHeader>
                            <DialogTitle>Add New Product</DialogTitle>
                        </DialogHeader>
                        <AddProductForm
                            onSuccess={() => {
                                setIsAddDialogOpen(false)
                                loadProducts()
                            }}
                        />
                    </DialogContent>
                </Dialog>
            </div>

            {/* Search */}
            <div className="flex items-center gap-4">
                <div className="relative flex-1 max-w-sm">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                        placeholder="Search products..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-10"
                    />
                </div>
                <Button variant="outline" size="icon" onClick={loadProducts}>
                    <RefreshCw className={cn("h-4 w-4", isLoading && "animate-spin")} />
                </Button>
            </div>

            {/* Products Grid */}
            {isLoading && products.length === 0 ? (
                <div className="flex items-center justify-center h-64">
                    <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
            ) : filteredProducts.length === 0 ? (
                <Card>
                    <CardContent className="flex flex-col items-center justify-center h-64">
                        <Package className="h-12 w-12 text-muted-foreground mb-4" />
                        <p className="text-lg font-medium">No products yet</p>
                        <p className="text-muted-foreground">Add your first product to get started</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {filteredProducts.map((product) => (
                        <Card key={product.id} className="overflow-hidden">
                            <div className="aspect-[4/3] bg-muted relative">
                                {product.images?.[0] ? (
                                    <img
                                        src={product.images[0]}
                                        alt={product.title}
                                        className="w-full h-full object-cover"
                                    />
                                ) : (
                                    <div className="w-full h-full flex items-center justify-center">
                                        <Package className="h-12 w-12 text-muted-foreground" />
                                    </div>
                                )}
                                <div className="absolute top-2 right-2">
                                    <button
                                        onClick={() => toggleWidget(product.id)}
                                        className={cn(
                                            "flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium transition-colors",
                                            product.widget_enabled
                                                ? "bg-green-500 text-white"
                                                : "bg-muted text-muted-foreground"
                                        )}
                                    >
                                        {product.widget_enabled ? (
                                            <>
                                                <ToggleRight className="h-3 w-3" />
                                                Widget On
                                            </>
                                        ) : (
                                            <>
                                                <ToggleLeft className="h-3 w-3" />
                                                Widget Off
                                            </>
                                        )}
                                    </button>
                                </div>
                            </div>
                            <CardHeader className="pb-2">
                                <CardTitle className="text-lg truncate">{product.title}</CardTitle>
                                <p className="text-sm text-muted-foreground">SKU: {product.sku}</p>
                            </CardHeader>
                            <CardContent>
                                <div className="flex items-center justify-between text-sm">
                                    <span className="text-muted-foreground">
                                        {product.sizes?.length || 0} sizes
                                    </span>
                                    <span className="text-muted-foreground">
                                        {formatDate(product.created_at)}
                                    </span>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            )}
        </div>
    )
}

// Add Product Form Component
function AddProductForm({ onSuccess }: { onSuccess: () => void }) {
    const [isLoading, setIsLoading] = useState(false)
    const { toast } = useToast()

    const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        setIsLoading(true)

        const formData = new FormData(e.currentTarget)
        const data = {
            sku: formData.get('sku') as string,
            title: formData.get('title') as string,
            brand: formData.get('brand') as string,
            category: formData.get('category') as string || 'other',
            description: formData.get('description') as string,
            images: [],
            sizes: [
                {
                    size_label: 'S',
                    chest_cm: parseInt(formData.get('chest_s') as string) || undefined,
                    shoulder_cm: parseInt(formData.get('shoulder_s') as string) || undefined,
                    waist_cm: parseInt(formData.get('waist_s') as string) || undefined,
                },
                {
                    size_label: 'M',
                    chest_cm: parseInt(formData.get('chest_m') as string) || undefined,
                    shoulder_cm: parseInt(formData.get('shoulder_m') as string) || undefined,
                    waist_cm: parseInt(formData.get('waist_m') as string) || undefined,
                },
                {
                    size_label: 'L',
                    chest_cm: parseInt(formData.get('chest_l') as string) || undefined,
                    shoulder_cm: parseInt(formData.get('shoulder_l') as string) || undefined,
                    waist_cm: parseInt(formData.get('waist_l') as string) || undefined,
                },
            ].filter(s => s.chest_cm || s.shoulder_cm || s.waist_cm),
        }

        try {
            await productApi.create(data as any)
            toast({
                title: 'Product added',
                description: 'Your product has been created successfully.',
            })
            onSuccess()
        } catch (error: any) {
            toast({
                variant: 'destructive',
                title: 'Failed to add product',
                description: error.response?.data?.detail || 'Please try again.',
            })
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                    <Label htmlFor="sku">SKU</Label>
                    <Input id="sku" name="sku" placeholder="PROD-001" required />
                </div>
                <div className="space-y-2">
                    <Label htmlFor="title">Product Name</Label>
                    <Input id="title" name="title" placeholder="Classic T-Shirt" required />
                </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                    <Label htmlFor="brand">Brand</Label>
                    <Input id="brand" name="brand" placeholder="Your Brand" />
                </div>
                <div className="space-y-2">
                    <Label htmlFor="category">Category</Label>
                    <select
                        id="category"
                        name="category"
                        className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    >
                        <option value="tops">Tops</option>
                        <option value="bottoms">Bottoms</option>
                        <option value="dresses">Dresses</option>
                        <option value="outerwear">Outerwear</option>
                        <option value="other">Other</option>
                    </select>
                </div>
            </div>
            <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Input id="description" name="description" placeholder="Product description..." />
            </div>

            {/* Size Chart */}
            <div className="space-y-2">
                <Label>Size Chart (cm)</Label>
                <div className="border rounded-lg overflow-hidden">
                    <table className="w-full text-sm">
                        <thead className="bg-muted">
                            <tr>
                                <th className="px-3 py-2 text-left">Size</th>
                                <th className="px-3 py-2 text-left">Chest</th>
                                <th className="px-3 py-2 text-left">Shoulder</th>
                                <th className="px-3 py-2 text-left">Waist</th>
                            </tr>
                        </thead>
                        <tbody>
                            {['S', 'M', 'L'].map((size) => (
                                <tr key={size} className="border-t">
                                    <td className="px-3 py-2 font-medium">{size}</td>
                                    <td className="px-3 py-2">
                                        <Input
                                            name={`chest_${size.toLowerCase()}`}
                                            type="number"
                                            placeholder="96"
                                            className="h-8"
                                        />
                                    </td>
                                    <td className="px-3 py-2">
                                        <Input
                                            name={`shoulder_${size.toLowerCase()}`}
                                            type="number"
                                            placeholder="44"
                                            className="h-8"
                                        />
                                    </td>
                                    <td className="px-3 py-2">
                                        <Input
                                            name={`waist_${size.toLowerCase()}`}
                                            type="number"
                                            placeholder="82"
                                            className="h-8"
                                        />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>

            <div className="flex justify-end gap-2">
                <Button type="submit" disabled={isLoading}>
                    {isLoading ? 'Adding...' : 'Add Product'}
                </Button>
            </div>
        </form>
    )
}
