'use client'
import React, { useEffect, useState } from 'react'
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Slider } from "@/components/ui/slider"
import { ScrollArea } from "@/components/ui/scroll-area"
import '@n8n/chat/style.css'

// Charts
import { CartesianGrid, Line, LineChart, XAxis, AreaChart, Area, Dot, RadialBarChart, PolarGrid, PolarRadiusAxis, RadialBar, ResponsiveContainer } from 'recharts'
import { ChartContainer, ChartTooltip, ChartTooltipContent, ChartLegend, ChartLegendContent, type ChartConfig } from "@/components/ui/chart"
import { Label as RLabel } from 'recharts'

// --------------------
// API types
// --------------------

type InputPayload = {
    id: number
    timestamp: string
    tipo_del_ultimo_mantenimiento: 'Cambio de quemadores' | 'Calibración sensores' | 'Limpieza cámara' | 'Revisión general'
    ubicacion_planta: 'Planta Callao (Simulada)' | 'Planta Sur' | 'Planta Norte'
    observaciones_ultimo_mantenimiento: string
    tipo_evento_ultima_operacion: 'Prueba de carga nominal' | 'Operación continua' | 'Arranque en frío' | 'Parada programada'
    nombre_maquina: string
    estado_mantenimiento: string
    tipo_proceso: string
    modelo: string
    fabricante: string
    temperatura_camara_C: number
    temperatura_escape_C: number
    temperatura_ambiente: number
    presion_gas_bar: number
    presion_aire_combustion_bar: number
    flujo_aire_combustion_m3_h: number
    produccion_kg: number
    humedad_producto_pct: number
    caudal_gas_nm3_h: number
    consumo_energetico_kWh: number
    energia_util_kWh: number
    dias_despues_ultima_operacion: number
    dias_despues_ultimo_mantenimiento: number
    duracion_ultima_operacion: number
    dias_despues_ultima_actualizacion: number
    anio_fabricacion: number
    produccion_activa: boolean
}

export type OutputPayload = {
    CEG: number
    Ahorro: number
    IE: number
    IFH: number
}

// --------------------
// Ranges and helpers
// --------------------

const RANGES = {
    temperatura_camara_C: [150, 220],
    temperatura_escape_C: [130, 200],
    temperatura_ambiente: [15, 35],
    presion_gas_bar: [2.0, 3.0],
    presion_aire_combustion_bar: [0.9, 1.3],
    flujo_aire_combustion_m3_h: [1500, 6000],
    produccion_kg: [50, 350],
    humedad_producto_pct: [4, 8],
    caudal_gas_nm3_h: [300, 1200],
    consumo_energetico_kWh: [3000, 13000],
    energia_util_kWh: [2500, 10000],
    dias_despues_ultimo_mantenimiento: [0, 60],
    dias_despues_ultima_operacion: [0, 30],
    duracion_ultima_operacion: [1, 48],
    dias_despues_ultima_actualizacion: [0, 30],
} as const

function clamp(n: number, [lo, hi]: readonly [number, number]) {
    return Math.min(Math.max(n, lo), hi)
}

function fmtTS(s: string) { return s }

// --------------------
// Charts demo data
// --------------------

const chartData = [
    { label: 't-5', visitors: 240, fill: 'var(--color-chrome)' },
    { label: 't-4', visitors: 260, fill: 'var(--color-safari)' },
    { label: 't-3', visitors: 220, fill: 'var(--color-firefox)' },
    { label: 't-2', visitors: 280, fill: 'var(--color-edge)' },
    { label: 't-1', visitors: 245, fill: 'var(--color-other)' },
]

const chartConfig: ChartConfig = {
    visitors: { label: 'CEG (Nm³/?)', color: 'var(--chart-1)' },
}

const chartData2 = [
    { month: 'Ene', desktop: 186, mobile: 80 },
    { month: 'Feb', desktop: 305, mobile: 200 },
    { month: 'Mar', desktop: 237, mobile: 120 },
    { month: 'Abr', desktop: 180, mobile: 160 },
]

const chartConfig2: ChartConfig = {
    desktop: { label: 'Consumo', color: 'var(--chart-1)' },
    mobile: { label: 'Ahorro', color: 'var(--chart-2)' },
}

// --------------------
// Component
// --------------------

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
const API_PATH = process.env.NEXT_PUBLIC_BACKEND_PATH || '/onepredict'
const N8N_CHAT_URL = process.env.NEXT_PUBLIC_N8N_CHAT_URL || 'https://ricardoacuna.app.n8n.cloud/webhook/9f4d4821-6686-4ed5-8c5c-e769369bf94c/chat'

export default function HornoDashboardAdapter() {
    // Init n8n chat widget on mount
    useEffect(() => {
        let mounted = true
        ;(async () => {
            try {
                const mod = await import('@n8n/chat')
                if (!mounted) return
                mod.createChat({ webhookUrl: N8N_CHAT_URL })
            } catch {}
        })()
        return () => { mounted = false }
    }, [])

    // Required/core fields
    const [timestamp, setTimestamp] = useState<string>('2024-01-01 00:00:00')
    const [id] = useState<number>(1)
    const [nombreMaquina, setNombreMaquina] = useState('Horno Rotativo ALICORP HR-2200')
    const [modelo, setModelo] = useState('HR-2200')
    const [fabricante, setFabricante] = useState('ALICORP')
    const [ubicacionPlanta, setUbicacionPlanta] = useState<'Planta Callao (Simulada)' | 'Planta Sur' | 'Planta Norte'>('Planta Callao (Simulada)')

    // Numeric controls
    const [temperaturaCamaraC, setTemperaturaCamaraC] = useState<number>(200)
    const [temperaturaEscapeC, setTemperaturaEscapeC] = useState<number>(170)
    const [temperaturaAmbiente, setTemperaturaAmbiente] = useState<number>(24)
    const [presionGasBar, setPresionGasBar] = useState<number>(2.4)
    const [presionAireCombustionBar, setPresionAireCombustionBar] = useState<number>(1.1)
    const [flujoAireCombustionM3H, setFlujoAireCombustionM3H] = useState<number>(2500)
    const [produccionKg, setProduccionKg] = useState<number>(120)
    const [humedadProductoPct, setHumedadProductoPct] = useState<number>(6)
    const [caudalGasNm3H, setCaudalGasNm3H] = useState<number>(450)
    const [consumoEnergeticoKWh, setConsumoEnergeticoKWh] = useState<number>(6000)
    const [energiaUtilKWh, setEnergiaUtilKWh] = useState<number>(5000)

    const [diasDespuesUltimoMantenimiento, setDiasDespuesUltimoMantenimiento] = useState<number>(5)
    const [tipoDelUltimoMantenimiento, setTipoDelUltimoMantenimiento] = useState<InputPayload['tipo_del_ultimo_mantenimiento']>('Calibración sensores')
    const [observacionesUltimoMantenimiento, setObservacionesUltimoMantenimiento] = useState<string>('Ajuste PID temperatura; mejora eficiencia térmica')

    const [diasDespuesUltimaOperacion, setDiasDespuesUltimaOperacion] = useState<number>(2)
    const [tipoEventoUltimaOperacion, setTipoEventoUltimaOperacion] = useState<InputPayload['tipo_evento_ultima_operacion']>('Prueba de carga nominal')
    const [duracionUltimaOperacion, setDuracionUltimaOperacion] = useState<number>(8)
    const [diasDespuesUltimaActualizacion, setDiasDespuesUltimaActualizacion] = useState<number>(1)
    const [anioFabricacion, setAnioFabricacion] = useState<number>(2020)

    const [estadoMantenimiento, setEstadoMantenimiento] = useState<string>('En observación')
    const [tipoProceso, setTipoProceso] = useState<string>('Continuo')
    const [produccionActiva, setProduccionActiva] = useState<boolean>(false)

    // Outputs from API
    const [output, setOutput] = useState<OutputPayload | null>(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    function buildPayload(): InputPayload {
        return {
            id,
            timestamp: fmtTS(timestamp),
            tipo_del_ultimo_mantenimiento: tipoDelUltimoMantenimiento,
            ubicacion_planta: ubicacionPlanta,
            observaciones_ultimo_mantenimiento: observacionesUltimoMantenimiento,
            tipo_evento_ultima_operacion: tipoEventoUltimaOperacion,
            nombre_maquina: nombreMaquina,
            estado_mantenimiento: estadoMantenimiento,
            tipo_proceso: tipoProceso,
            modelo,
            fabricante,
            temperatura_camara_C: clamp(temperaturaCamaraC, RANGES.temperatura_camara_C as any),
            temperatura_escape_C: clamp(temperaturaEscapeC, RANGES.temperatura_escape_C as any),
            temperatura_ambiente: clamp(temperaturaAmbiente, RANGES.temperatura_ambiente as any),
            presion_gas_bar: clamp(presionGasBar, RANGES.presion_gas_bar as any),
            presion_aire_combustion_bar: clamp(presionAireCombustionBar, RANGES.presion_aire_combustion_bar as any),
            flujo_aire_combustion_m3_h: clamp(flujoAireCombustionM3H, RANGES.flujo_aire_combustion_m3_h as any),
            produccion_kg: clamp(produccionKg, RANGES.produccion_kg as any),
            humedad_producto_pct: clamp(humedadProductoPct, RANGES.humedad_producto_pct as any),
            caudal_gas_nm3_h: clamp(caudalGasNm3H, RANGES.caudal_gas_nm3_h as any),
            consumo_energetico_kWh: clamp(consumoEnergeticoKWh, RANGES.consumo_energetico_kWh as any),
            energia_util_kWh: clamp(energiaUtilKWh, RANGES.energia_util_kWh as any),
            dias_despues_ultima_operacion: clamp(diasDespuesUltimaOperacion, RANGES.dias_despues_ultima_operacion as any),
            dias_despues_ultimo_mantenimiento: clamp(diasDespuesUltimoMantenimiento, RANGES.dias_despues_ultimo_mantenimiento as any),
            duracion_ultima_operacion: clamp(duracionUltimaOperacion, RANGES.duracion_ultima_operacion as any),
            dias_despues_ultima_actualizacion: clamp(diasDespuesUltimaActualizacion, RANGES.dias_despues_ultima_actualizacion as any),
            anio_fabricacion: anioFabricacion,
            produccion_activa: produccionActiva,
        }
    }

    async function handleCalcular() {
        setLoading(true)
        setError(null)
        setOutput(null)
        try {
            const payload = buildPayload()
            const resp = await fetch(`${BACKEND}${API_PATH}`.replace(/\/$/, ''), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            })
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
            const out: OutputPayload = await resp.json()
            if (typeof out?.CEG !== 'number') throw new Error('Respuesta inválida del backend')
            setOutput(out)
        } catch (e: any) {
            setError(e?.message || 'Error desconocido')
        } finally {
            setLoading(false)
        }
    }

    // Radial chart: hard-coded 70% and orange
    const ahorroRadial = 70
    const radialData = [{ name: 'meta', value: ahorroRadial }]

    return (
        <div className="gap-4 p-4 flex flex-col">
            {/* Header */}
            <div className="rounded-xl bg-highlight px-6 py-4 text-3xl font-bold text-white flex justify-between">
                <h1>ALICORP</h1>
                <div className="flex items-center justify-between gap-3">
                    <Select defaultValue={modelo} onValueChange={(v) => setModelo(v)}>
                        <SelectTrigger className="w-[280px]"><SelectValue placeholder="Horno" /></SelectTrigger>
                        <SelectContent>
                            <SelectItem value="HR-2200">HORNO ROTATIVO ALICORP HR-2200</SelectItem>
                        </SelectContent>
                    </Select>
                    <div className={`w-3 h-3 rounded-full ${produccionActiva ? 'bg-green-500' : 'bg-zinc-400'}`} />
                </div>
            </div>

            {/* KPI cards */}
            <div className="grid grid-cols-4 gap-4">
                <Card className="px-4 h-full">
                    <div className="flex flex-col items-center justify-center py-3">
                        <h2 className="text-sm text-center">CONSUMO ESPECÍFICO DE GAS</h2>
                        <p className="text-lg font-bold text-black">{output?.CEG ?? '—'} <span className="text-xs">Nm³</span></p>
                    </div>
                </Card>
                <Card className="px-4 h-full">
                    <div className="flex flex-col items-center justify-center py-3">
                        <h2 className="text-sm text-center">INTENSIDAD DE EMISIONES</h2>
                        <p className="text-lg font-bold text-black">{output ? (output.IE * 100).toFixed(0) : '—'}<span className="text-xs">%</span></p>
                    </div>
                </Card>
                <Card className="px-4 h-full">
                    <div className="flex flex-col items-center justify-center py-3">
                        <h2 className="text-sm text-center">AHORRO ENERGÉTICO</h2>
                        <p className="text-lg font-bold text-black">{output?.Ahorro ?? '—'} <span className="text-xs">%</span></p>
                    </div>
                </Card>
                <Card className="px-4 h-full">
                    <div className="flex flex-col items-center justify-center py-3">
                        <h2 className="text-sm text-center">ÍNDICE FUGAS/SOBRECONSUMO</h2>
                        <p className="text-lg font-bold text-black">{output?.IFH ?? '—'}</p>
                    </div>
                </Card>
            </div>

            <div className="grid grid-cols-2 gap-4">
                {/* Left column */}
                <div className="gap-4 flex flex-col">
                    <div className="bg-highlight text-center rounded-lg text-white font-semibold p-2">CEG - CONSUMO DE GAS</div>
                    <Card className={'h-[280px]'}>
                        <CardContent>
                            <ChartContainer config={chartConfig}>
                                <div className="h-[220px] w-full">
                                    <ResponsiveContainer width="100%" height="100%">
                                        <LineChart data={chartData} margin={{ top: 12, left: 12, right: 12 }}>
                                            <CartesianGrid vertical={false} />
                                            <ChartTooltip cursor={false} content={<ChartTooltipContent indicator="line" nameKey="visitors" hideLabel />} />
                                            <Line dataKey="visitors" type="natural" stroke="var(--color-visitors)" strokeWidth={2}
                                                  dot={({ payload, ...props }: any) => <Dot key={payload.label} r={5} cx={props.cx} cy={props.cy} fill={payload.fill} stroke={payload.fill} />} />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </div>
                            </ChartContainer>
                        </CardContent>
                    </Card>

                    {/* Quick controls */}
                    <Card className="px-4 py-3">
                        <p className="font-medium mb-1">Temperatura de la cámara</p>
                        <div className="flex items-center gap-4">
                            <Slider value={[temperaturaCamaraC]} min={RANGES.temperatura_camara_C[0]} max={RANGES.temperatura_camara_C[1]} step={0.5} onValueChange={(v) => setTemperaturaCamaraC(v[0])} />
                            <p className="text-lg font-bold whitespace-nowrap">{temperaturaCamaraC.toFixed(1)}°C</p>
                        </div>
                    </Card>
                    <Card className="px-4 py-3">
                        <p className="font-medium mb-1">Caudal de gas (Nm³/h)</p>
                        <div className="flex items-center gap-4">
                            <Slider value={[caudalGasNm3H]} min={RANGES.caudal_gas_nm3_h[0]} max={RANGES.caudal_gas_nm3_h[1]} step={10} onValueChange={(v) => setCaudalGasNm3H(v[0])} />
                            <p className="text-lg font-bold whitespace-nowrap">{caudalGasNm3H.toFixed(0)} Nm³/h</p>
                        </div>
                    </Card>
                    <Card className="px-4 py-3">
                        <p className="font-medium mb-1">Consumo energético (kWh)</p>
                        <div className="flex items-center gap-4">
                            <Slider value={[consumoEnergeticoKWh]} min={RANGES.consumo_energetico_kWh[0]} max={RANGES.consumo_energetico_kWh[1]} step={50} onValueChange={(v) => setConsumoEnergeticoKWh(v[0])} />
                            <p className="text-lg font-bold whitespace-nowrap">{consumoEnergeticoKWh.toFixed(0)} kWh</p>
                        </div>
                    </Card>

                    {/* Submit */}
                    <div className="flex items-center gap-3">
                        <Button onClick={handleCalcular} disabled={loading}>{loading ? 'Calculando…' : 'Calcular métricas'}</Button>
                        {error && <span className="text-red-600 text-sm">{error}</span>}
                    </div>
                </div>

                {/* Right column */}
                <div className="flex flex-col gap-4">
                    <div className="bg-highlight text-center rounded-lg text-white font-semibold p-2">OVERVIEW DEL AHORRO ENERGÉTICO</div>
                    <Card className={'h-[280px]'}>
                        <CardContent>
                            <ChartContainer config={chartConfig2}>
                                <div className="h-[220px] w-full">
                                    <ResponsiveContainer width="100%" height="100%">
                                        <AreaChart data={chartData2} margin={{ left: 12, right: 12 }}>
                                            <CartesianGrid vertical={false} />
                                            <XAxis dataKey="month" tickLine={false} axisLine={false} tickMargin={8} />
                                            <ChartTooltip cursor={false} content={<ChartTooltipContent indicator="line" />} />
                                            <Area dataKey="mobile" type="natural" fill="var(--color-mobile)" fillOpacity={0.4} stroke="var(--color-mobile)" stackId="a" />
                                            <Area dataKey="desktop" type="natural" fill="var(--color-desktop)" fillOpacity={0.4} stroke="var(--color-desktop)" stackId="a" />
                                            <ChartLegend content={<ChartLegendContent />} />
                                        </AreaChart>
                                    </ResponsiveContainer>
                                </div>
                            </ChartContainer>
                        </CardContent>
                    </Card>

                    <div className="grid grid-cols-2 gap-4">
                        {/* Left: Radial chart */}
                        <div className="flex flex-col items-center gap-4">
                            <div className="bg-highlight text-center rounded-lg w-full text-white font-semibold p-2">% DE META DE AHORRO ENERGÉTICO</div>
                            <Card className="flex flex-col w-full">
                                <CardContent className="flex-1 pb-4">
                                    <div className="mx-auto aspect-square max-h-[250px] w-full">
                                        <ResponsiveContainer width="100%" height="100%">
                                            <RadialBarChart data={radialData} startAngle={90} endAngle={450} innerRadius={80} outerRadius={110}>
                                                <PolarGrid gridType="circle" radialLines={false} stroke="none" className="first:fill-muted last:fill-background" polarRadius={[86, 74]} />
                                                <RadialBar dataKey="value" background cornerRadius={10} fill="#f97316" />
                                                <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} tickLine={false} axisLine={false}>
                                                    <RLabel content={({ viewBox }: any) => {
                                                        if (viewBox && 'cx' in viewBox && 'cy' in viewBox) {
                                                            return (
                                                                <text x={viewBox.cx} y={viewBox.cy} textAnchor="middle" dominantBaseline="middle">
                                                                    <tspan x={viewBox.cx} y={viewBox.cy} className="fill-foreground text-4xl font-bold">{ahorroRadial}</tspan>
                                                                    <tspan x={viewBox.cx} y={(viewBox.cy || 0) + 24} className="fill-muted-foreground">% ahorro</tspan>
                                                                </text>
                                                            )
                                                        }
                                                        return null
                                                    }} />
                                                </PolarRadiusAxis>
                                            </RadialBarChart>
                                        </ResponsiveContainer>
                                    </div>
                                    <div className="mt-4 w-full h-3 bg-muted rounded-full overflow-hidden">
                                        <div className="h-full" style={{ width: `${ahorroRadial}%`, backgroundColor: '#f97316' }} />
                                    </div>
                                </CardContent>
                            </Card>
                        </div>

                        {/* Right: Parámetros básicos en ScrollArea */}
                        <div className="flex flex-col gap-4">
                            <div className="bg-highlight text-center rounded-lg w-full text-white font-semibold p-2">PARÁMETROS BÁSICOS</div>
                            <Card className="w-full">
                                <CardContent className="">
                                    <ScrollArea className="h-[295px] pr-3">
                                        <div className="grid grid-cols-2 gap-3">
                                            <div className="col-span-2">
                                                <Label>Timestamp</Label>
                                                <Input value={timestamp} onChange={(e) => setTimestamp(e.target.value)} placeholder="YYYY-MM-DD HH:mm:ss" />
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Nombre de máquina</Label>
                                                <Input value={nombreMaquina} onChange={(e) => setNombreMaquina(e.target.value)} />
                                            </div>
                                            <div>
                                                <Label>Modelo</Label>
                                                <Input value={modelo} onChange={(e) => setModelo(e.target.value)} />
                                            </div>
                                            <div>
                                                <Label>Fabricante</Label>
                                                <Input value={fabricante} onChange={(e) => setFabricante(e.target.value)} />
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Ubicación</Label>
                                                <Select value={ubicacionPlanta} onValueChange={(v: any) => setUbicacionPlanta(v)}>
                                                    <SelectTrigger><SelectValue placeholder="Planta" /></SelectTrigger>
                                                    <SelectContent>
                                                        <SelectItem value="Planta Callao (Simulada)">Planta Callao (Simulada)</SelectItem>
                                                        <SelectItem value="Planta Sur">Planta Sur</SelectItem>
                                                        <SelectItem value="Planta Norte">Planta Norte</SelectItem>
                                                    </SelectContent>
                                                </Select>
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Tipo último mantenimiento</Label>
                                                <Select value={tipoDelUltimoMantenimiento} onValueChange={(v: any) => setTipoDelUltimoMantenimiento(v)}>
                                                    <SelectTrigger><SelectValue placeholder="Tipo" /></SelectTrigger>
                                                    <SelectContent>
                                                        <SelectItem value="Cambio de quemadores">Cambio de quemadores</SelectItem>
                                                        <SelectItem value="Calibración sensores">Calibración sensores</SelectItem>
                                                        <SelectItem value="Limpieza cámara">Limpieza cámara</SelectItem>
                                                        <SelectItem value="Revisión general">Revisión general</SelectItem>
                                                    </SelectContent>
                                                </Select>
                                            </div>
                                            <div>
                                                <Label>Días desde último mant.</Label>
                                                <Input type="number" value={diasDespuesUltimoMantenimiento} onChange={(e) => setDiasDespuesUltimoMantenimiento(clamp(+e.target.value, RANGES.dias_despues_ultimo_mantenimiento as any))} />
                                            </div>
                                            <div>
                                                <Label>Estado mant.</Label>
                                                <Input value={estadoMantenimiento} onChange={(e) => setEstadoMantenimiento(e.target.value)} />
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Observaciones último mantenimiento</Label>
                                                <Textarea value={observacionesUltimoMantenimiento} onChange={(e) => setObservacionesUltimoMantenimiento(e.target.value)} rows={2} />
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Tipo última operación</Label>
                                                <Select value={tipoEventoUltimaOperacion} onValueChange={(v: any) => setTipoEventoUltimaOperacion(v)}>
                                                    <SelectTrigger><SelectValue placeholder="Evento" /></SelectTrigger>
                                                    <SelectContent>
                                                        <SelectItem value="Prueba de carga nominal">Prueba de carga nominal</SelectItem>
                                                        <SelectItem value="Operación continua">Operación continua</SelectItem>
                                                        <SelectItem value="Arranque en frío">Arranque en frío</SelectItem>
                                                        <SelectItem value="Parada programada">Parada programada</SelectItem>
                                                    </SelectContent>
                                                </Select>
                                            </div>
                                            <div>
                                                <Label>Días desde última op.</Label>
                                                <Input type="number" value={diasDespuesUltimaOperacion} onChange={(e) => setDiasDespuesUltimaOperacion(clamp(+e.target.value, RANGES.dias_despues_ultima_operacion as any))} />
                                            </div>
                                            <div>
                                                <Label>Duración última op. (h)</Label>
                                                <Input type="number" value={duracionUltimaOperacion} onChange={(e) => setDuracionUltimaOperacion(clamp(+e.target.value, RANGES.duracion_ultima_operacion as any))} />
                                            </div>
                                            <div>
                                                <Label>Días desde última actualización</Label>
                                                <Input type="number" value={diasDespuesUltimaActualizacion} onChange={(e) => setDiasDespuesUltimaActualizacion(clamp(+e.target.value, RANGES.dias_despues_ultima_actualizacion as any))} />
                                            </div>
                                            <div>
                                                <Label>Año de fabricación</Label>
                                                <Input type="number" value={anioFabricacion} onChange={(e) => setAnioFabricacion(+e.target.value)} />
                                            </div>
                                            <div className="flex items-center gap-2 col-span-2">
                                                <Switch checked={produccionActiva} onCheckedChange={setProduccionActiva} id="produccion_activa" />
                                                <Label htmlFor="produccion_activa">Producción activa</Label>
                                            </div>
                                            <div className="col-span-2">
                                                <Label>Tipo de proceso</Label>
                                                <Input value={tipoProceso} onChange={(e) => setTipoProceso(e.target.value)} />
                                            </div>
                                        </div>
                                    </ScrollArea>
                                </CardContent>
                            </Card>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
