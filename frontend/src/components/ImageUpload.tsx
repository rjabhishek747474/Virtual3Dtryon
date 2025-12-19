/**
 * Image Upload Component
 * Drag-and-drop image upload with preview
 */

import { useState, useCallback, useRef } from 'react'
import { Upload, X, Image as ImageIcon, Camera } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ImageUploadProps {
    onImageSelect: (imageData: string | null) => void
    currentImage: string | null
    label?: string
    description?: string
    className?: string
    maxSizeMB?: number
    acceptedFormats?: string[]
}

export default function ImageUpload({
    onImageSelect,
    currentImage,
    label = 'Upload Photo',
    description = 'Drag and drop or click to upload',
    className,
    maxSizeMB = 5,
    acceptedFormats = ['image/jpeg', 'image/png', 'image/webp']
}: ImageUploadProps) {
    const [isDragging, setIsDragging] = useState(false)
    const [error, setError] = useState('')
    const fileInputRef = useRef<HTMLInputElement>(null)

    const validateFile = (file: File): boolean => {
        // Check format
        if (!acceptedFormats.includes(file.type)) {
            setError(`Please upload ${acceptedFormats.map(f => f.split('/')[1]).join(', ')} files only`)
            return false
        }

        // Check size
        const sizeMB = file.size / (1024 * 1024)
        if (sizeMB > maxSizeMB) {
            setError(`File size must be less than ${maxSizeMB}MB`)
            return false
        }

        setError('')
        return true
    }

    const processFile = (file: File) => {
        if (!validateFile(file)) return

        const reader = new FileReader()
        reader.onload = (e) => {
            const result = e.target?.result as string
            onImageSelect(result)
        }
        reader.onerror = () => {
            setError('Failed to read file')
        }
        reader.readAsDataURL(file)
    }

    const handleDragOver = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(true)
    }, [])

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)
    }, [])

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        setIsDragging(false)

        const files = e.dataTransfer.files
        if (files.length > 0) {
            processFile(files[0])
        }
    }, [])

    const handleClick = () => {
        fileInputRef.current?.click()
    }

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files
        if (files && files.length > 0) {
            processFile(files[0])
        }
    }

    const handleRemove = (e: React.MouseEvent) => {
        e.stopPropagation()
        onImageSelect(null)
        if (fileInputRef.current) {
            fileInputRef.current.value = ''
        }
    }

    return (
        <div className={className}>
            {label && (
                <label className="block text-sm font-medium text-white/80 mb-2">
                    {label}
                </label>
            )}

            <input
                ref={fileInputRef}
                type="file"
                accept={acceptedFormats.join(',')}
                onChange={handleFileChange}
                className="hidden"
            />

            <div
                onClick={handleClick}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={cn(
                    "relative cursor-pointer rounded-xl border-2 border-dashed transition-all duration-200",
                    "flex flex-col items-center justify-center overflow-hidden",
                    isDragging
                        ? "border-purple-400 bg-purple-500/20 scale-[1.02]"
                        : currentImage
                            ? "border-green-500/50 bg-green-500/10"
                            : "border-white/20 bg-white/5 hover:border-purple-400/50 hover:bg-white/10",
                    "min-h-[200px]"
                )}
            >
                {currentImage ? (
                    // Image Preview
                    <div className="relative w-full h-full min-h-[200px]">
                        <img
                            src={currentImage}
                            alt="Uploaded preview"
                            className="w-full h-full object-contain max-h-[300px]"
                        />
                        <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent opacity-0 hover:opacity-100 transition-opacity">
                            <div className="absolute bottom-4 left-0 right-0 flex justify-center gap-2">
                                <button
                                    onClick={handleRemove}
                                    className="px-4 py-2 bg-red-500/80 hover:bg-red-500 rounded-lg text-white text-sm flex items-center gap-2 transition-colors"
                                >
                                    <X className="h-4 w-4" />
                                    Remove
                                </button>
                            </div>
                        </div>
                        <div className="absolute top-3 right-3 p-2 bg-green-500/80 rounded-full">
                            <ImageIcon className="h-4 w-4 text-white" />
                        </div>
                    </div>
                ) : (
                    // Upload Zone
                    <div className="p-8 text-center">
                        <div className={cn(
                            "mx-auto h-16 w-16 rounded-full flex items-center justify-center mb-4 transition-colors",
                            isDragging ? "bg-purple-500/30" : "bg-white/10"
                        )}>
                            {isDragging ? (
                                <Upload className="h-8 w-8 text-purple-400" />
                            ) : (
                                <Camera className="h-8 w-8 text-white/50" />
                            )}
                        </div>
                        <p className="text-white/80 font-medium mb-1">
                            {isDragging ? 'Drop your image here' : description}
                        </p>
                        <p className="text-white/40 text-sm">
                            JPG, PNG or WebP • Max {maxSizeMB}MB
                        </p>
                    </div>
                )}
            </div>

            {error && (
                <p className="mt-2 text-sm text-red-400">{error}</p>
            )}
        </div>
    )
}
