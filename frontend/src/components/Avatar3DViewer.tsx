/**
 * Avatar 3D Viewer Component
 * Loads GLB meshes from the backend avatar generator service
 * and renders them using Three.js with OrbitControls
 */

import { useRef, useState, useEffect, useCallback } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { Loader2, RotateCcw, Download, Play, Pause, User, AlertCircle, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { avatarApi, AvatarRequest } from '@/lib/api'

interface Avatar3DViewerProps {
    userImage: string | null
    productImage?: string | null
    measurements: {
        height_cm: number
        chest_cm: number
        waist_cm: number
        hip_cm: number
    }
    isGenerating?: boolean
    className?: string
}

// Placeholder when no image
function PlaceholderView() {
    return (
        <div className="flex flex-col items-center justify-center h-full text-center px-4">
            <div className="h-24 w-24 rounded-full bg-white/10 flex items-center justify-center mb-4">
                <User className="h-12 w-12 text-white/40" />
            </div>
            <p className="text-lg font-medium text-white/80 mb-2">Upload Your Photo</p>
            <p className="text-sm text-white/50">to generate your 3D avatar</p>
        </div>
    )
}

export default function Avatar3DViewer({
    userImage,
    measurements,
    isGenerating = false,
    className
}: Avatar3DViewerProps) {
    const containerRef = useRef<HTMLDivElement>(null)
    const rendererRef = useRef<THREE.WebGLRenderer | null>(null)
    const sceneRef = useRef<THREE.Scene | null>(null)
    const cameraRef = useRef<THREE.PerspectiveCamera | null>(null)
    const controlsRef = useRef<OrbitControls | null>(null)
    const modelRef = useRef<THREE.Group | null>(null)
    const animationRef = useRef<number>(0)

    const [autoRotate, setAutoRotate] = useState(true)
    const [hasError, setHasError] = useState(false)
    const [errorMessage, setErrorMessage] = useState('')
    const [isLoading, setIsLoading] = useState(false)
    const [avatarMethod, setAvatarMethod] = useState<string>('')

    // Initialize Three.js scene (once)
    const initScene = useCallback(() => {
        if (!containerRef.current) return null

        // Create scene
        const scene = new THREE.Scene()
        scene.background = new THREE.Color(0x1e293b)
        sceneRef.current = scene

        // Create camera
        const camera = new THREE.PerspectiveCamera(
            45,
            containerRef.current.clientWidth / containerRef.current.clientHeight,
            0.1,
            100
        )
        camera.position.set(0, 0.8, 3)
        cameraRef.current = camera

        // Create renderer
        const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
        renderer.setSize(containerRef.current.clientWidth, containerRef.current.clientHeight)
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
        renderer.shadowMap.enabled = true
        containerRef.current.appendChild(renderer.domElement)
        rendererRef.current = renderer

        // Add lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
        scene.add(ambientLight)

        const directionalLight = new THREE.DirectionalLight(0xffffff, 1)
        directionalLight.position.set(5, 5, 5)
        directionalLight.castShadow = true
        scene.add(directionalLight)

        const backLight = new THREE.DirectionalLight(0xffffff, 0.5)
        backLight.position.set(-5, 3, -5)
        scene.add(backLight)

        // Add point light for better visibility
        const pointLight = new THREE.PointLight(0xffffff, 0.4)
        pointLight.position.set(0, 2, 2)
        scene.add(pointLight)

        // Add floor grid
        const gridHelper = new THREE.GridHelper(10, 10, 0x444444, 0x333333)
        gridHelper.position.y = -1.2
        scene.add(gridHelper)

        // Add orbit controls
        const controls = new OrbitControls(camera, renderer.domElement)
        controls.enableDamping = true
        controls.dampingFactor = 0.05
        controls.enablePan = false
        controls.minDistance = 1.5
        controls.maxDistance = 6
        controls.minPolarAngle = Math.PI / 4
        controls.maxPolarAngle = Math.PI / 1.5
        controls.target.set(0, 0.5, 0)
        controls.update()
        controlsRef.current = controls

        return { scene, camera, renderer, controls }
    }, [])

    // Load GLB model from base64 data
    const loadGLB = useCallback((glbBase64: string, scene: THREE.Scene) => {
        return new Promise<THREE.Group>((resolve, reject) => {
            const loader = new GLTFLoader()

            // Convert base64 to binary
            const binaryString = atob(glbBase64)
            const bytes = new Uint8Array(binaryString.length)
            for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i)
            }
            const arrayBuffer = bytes.buffer

            loader.parse(
                arrayBuffer,
                '',
                (gltf) => {
                    const model = gltf.scene

                    // Center and scale the model
                    const box = new THREE.Box3().setFromObject(model)
                    const center = box.getCenter(new THREE.Vector3())
                    const size = box.getSize(new THREE.Vector3())

                    // Center horizontally, keep feet on ground
                    model.position.x = -center.x
                    model.position.z = -center.z
                    model.position.y = -box.min.y - 1  // Place feet at y = -1

                    // Scale to reasonable size (about 2 units tall)
                    const maxDim = Math.max(size.x, size.y, size.z)
                    if (maxDim > 2.5) {
                        const scale = 2.5 / maxDim
                        model.scale.setScalar(scale)
                    }

                    // Add materials if missing
                    model.traverse((child) => {
                        if (child instanceof THREE.Mesh) {
                            if (!child.material) {
                                child.material = new THREE.MeshStandardMaterial({
                                    color: 0x7c3aed,
                                    roughness: 0.5,
                                    metalness: 0.1
                                })
                            }
                            child.castShadow = true
                            child.receiveShadow = true
                        }
                    })

                    scene.add(model)
                    resolve(model)
                },
                (error) => {
                    reject(error)
                }
            )
        })
    }, [])

    // Generate and load avatar from backend
    const generateAvatar = useCallback(async () => {
        if (!userImage || !containerRef.current) return

        setIsLoading(true)
        setHasError(false)
        setErrorMessage('')

        try {
            // Initialize scene if not already done
            let scene = sceneRef.current
            if (!scene) {
                const result = initScene()
                if (!result) {
                    throw new Error('Failed to initialize 3D scene')
                }
                scene = result.scene
            }

            // Remove existing model
            if (modelRef.current && scene) {
                scene.remove(modelRef.current)
                modelRef.current = null
            }

            // Request avatar from backend
            // Extract base64 from data URL (format: data:image/xxx;base64,XXXXX)
            let photoBase64: string | undefined
            if (userImage && userImage.includes('base64,')) {
                photoBase64 = userImage.split('base64,')[1]
            }

            const request: AvatarRequest = {
                height_cm: measurements.height_cm,
                chest_cm: measurements.chest_cm,
                waist_cm: measurements.waist_cm,
                hip_cm: measurements.hip_cm,
                gender: 'neutral',
                photo_base64: photoBase64
            }

            const response = await avatarApi.generate(request)

            // Load the GLB model
            const model = await loadGLB(response.glb_base64, scene)
            modelRef.current = model
            setAvatarMethod(response.method)

            setIsLoading(false)
        } catch (error) {
            console.error('Avatar generation failed:', error)
            setHasError(true)
            setErrorMessage(error instanceof Error ? error.message : 'Failed to generate avatar')
            setIsLoading(false)
        }
    }, [userImage, measurements, initScene, loadGLB])

    // Initialize scene on mount
    useEffect(() => {
        if (!containerRef.current) return
        if (sceneRef.current) return // Already initialized

        initScene()
    }, [initScene])

    // Animation loop
    useEffect(() => {
        if (!rendererRef.current || !sceneRef.current || !cameraRef.current) return

        const renderer = rendererRef.current
        const scene = sceneRef.current
        const camera = cameraRef.current
        const controls = controlsRef.current

        const animate = () => {
            animationRef.current = requestAnimationFrame(animate)

            if (modelRef.current && autoRotate) {
                modelRef.current.rotation.y += 0.008
            }

            if (controls) {
                controls.update()
            }

            renderer.render(scene, camera)
        }

        animate()

        return () => {
            cancelAnimationFrame(animationRef.current)
        }
    }, [autoRotate, isLoading])

    // Generate avatar when userImage or measurements change
    useEffect(() => {
        if (userImage) {
            generateAvatar()
        }
    }, [userImage, measurements.height_cm, measurements.chest_cm, measurements.waist_cm, measurements.hip_cm])

    // Handle resize
    useEffect(() => {
        const handleResize = () => {
            if (!containerRef.current || !cameraRef.current || !rendererRef.current) return
            const camera = cameraRef.current
            const renderer = rendererRef.current
            camera.aspect = containerRef.current.clientWidth / containerRef.current.clientHeight
            camera.updateProjectionMatrix()
            renderer.setSize(containerRef.current.clientWidth, containerRef.current.clientHeight)
        }

        window.addEventListener('resize', handleResize)
        return () => window.removeEventListener('resize', handleResize)
    }, [])

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            cancelAnimationFrame(animationRef.current)
            if (rendererRef.current) {
                rendererRef.current.dispose()
            }
            if (controlsRef.current) {
                controlsRef.current.dispose()
            }
        }
    }, [])

    const handleDownload = () => {
        if (!rendererRef.current) return
        const dataUrl = rendererRef.current.domElement.toDataURL('image/png')
        const link = document.createElement('a')
        link.download = `matchfashion-avatar-${Date.now()}.png`
        link.href = dataUrl
        link.click()
    }

    const handleReset = () => {
        if (controlsRef.current && cameraRef.current) {
            cameraRef.current.position.set(0, 0.8, 3)
            controlsRef.current.target.set(0, 0.5, 0)
            controlsRef.current.update()
        }
        setAutoRotate(true)
    }

    const handleRetry = () => {
        generateAvatar()
    }

    return (
        <div className={cn("relative rounded-xl overflow-hidden bg-gradient-to-br from-slate-800 to-slate-900", className)}>
            {/* 3D Canvas Container */}
            <div className="aspect-[3/4] relative">
                {/* Always render the canvas container */}
                <div ref={containerRef} className="w-full h-full absolute inset-0" />

                {/* Overlays on top of canvas */}
                {isGenerating && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/40 backdrop-blur-sm z-10">
                        <div className="relative">
                            <div className="h-20 w-20 rounded-full border-4 border-purple-500/30 border-t-purple-500 animate-spin" />
                            <div className="absolute inset-0 flex items-center justify-center">
                                <Loader2 className="h-8 w-8 text-purple-400 animate-pulse" />
                            </div>
                        </div>
                        <p className="mt-4 text-white font-medium">Generating Avatar...</p>
                        <p className="text-white/50 text-sm">This may take a few seconds</p>
                    </div>
                )}

                {hasError && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-4 bg-slate-800/95 z-10">
                        <AlertCircle className="h-12 w-12 text-red-400 mb-4" />
                        <p className="text-white/80 font-medium mb-2">Avatar Generation Failed</p>
                        <p className="text-white/50 text-sm mb-4 max-w-[200px]">
                            {errorMessage || 'Could not connect to avatar service'}
                        </p>
                        <Button size="sm" variant="outline" onClick={handleRetry}>
                            <RefreshCw className="h-4 w-4 mr-2" />
                            Retry
                        </Button>
                    </div>
                )}

                {!userImage && !isGenerating && !hasError && (
                    <div className="absolute inset-0 z-10">
                        <PlaceholderView />
                    </div>
                )}

                {isLoading && userImage && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center z-10 bg-slate-800/90">
                        <Loader2 className="h-10 w-10 animate-spin text-purple-400 mb-3" />
                        <p className="text-white/80 font-medium">Generating 3D Avatar...</p>
                        <p className="text-white/50 text-sm">Processing body measurements</p>
                    </div>
                )}
            </div>

            {/* Controls */}
            <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setAutoRotate(!autoRotate)}
                        className="h-8 w-8 bg-white/10 hover:bg-white/20 text-white"
                        title={autoRotate ? 'Pause rotation' : 'Auto-rotate'}
                        disabled={!userImage || hasError}
                    >
                        {autoRotate ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                    </Button>
                    <Button
                        variant="ghost"
                        size="icon"
                        onClick={handleReset}
                        className="h-8 w-8 bg-white/10 hover:bg-white/20 text-white"
                        title="Reset view"
                        disabled={!userImage || hasError}
                    >
                        <RotateCcw className="h-4 w-4" />
                    </Button>
                </div>

                {userImage && !hasError && !isLoading && (
                    <Button
                        variant="ghost"
                        size="sm"
                        onClick={handleDownload}
                        className="bg-white/10 hover:bg-white/20 text-white"
                    >
                        <Download className="h-4 w-4 mr-2" />
                        Download
                    </Button>
                )}
            </div>

            {/* Measurements overlay */}
            {userImage && !hasError && !isLoading && (
                <div className="absolute top-4 left-4 bg-black/40 backdrop-blur-sm rounded-lg px-3 py-2 text-xs text-white/70">
                    <div>Height: {measurements.height_cm}cm</div>
                    <div>Chest: {measurements.chest_cm}cm</div>
                    <div>Waist: {measurements.waist_cm}cm</div>
                    <div>Hip: {measurements.hip_cm}cm</div>
                </div>
            )}

            {/* 3D indicator badge */}
            {userImage && !hasError && !isLoading && (
                <div className="absolute top-4 right-4 bg-purple-500/80 rounded-full px-3 py-1 text-xs text-white font-medium">
                    3D {avatarMethod ? `(${avatarMethod})` : ''} • Drag to rotate
                </div>
            )}
        </div>
    )
}
