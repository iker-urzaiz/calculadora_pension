"""
Simulador educativo de competencia oligopolística en fast food.

Este script implementa una interfaz gráfica con Tkinter para analizar cómo las
estrategias de precio y no precio afectan la cuota de mercado y la rentabilidad
en un oligopolio (McDonald's, Burger King y KFC).
"""

from __future__ import annotations

from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk
from typing import Dict
import math

# -----------------------
# Parámetros globales del mercado
# -----------------------
TOTAL_DEMANDA = 1_000_000
EMPRESAS = ["McDonald's", "Burger King", "KFC"]

# Costes fijos base y multiplicadores de costes estratégicos (simplificados)
COSTE_FIJO_BASE = {
    "McDonald's": 2_000_000,
    "Burger King": 1_700_000,
    "KFC": 1_500_000,
}
COSTE_PUBLICIDAD_FACTOR = 12_000   # coste aproximado por punto de publicidad
COSTE_COBERTURA_FACTOR = 210_000   # coste por nivel relativo de cobertura


@dataclass
class EstrategiaEmpresa:
    """Variables estratégicas elegidas por una empresa."""

    precio: float
    publicidad: float
    calidad: float
    cobertura: float
    rapidez: float
    coste_variable_unitario: float


@dataclass
class ResultadoEmpresa:
    """Resultados económicos de una empresa tras la simulación."""

    atractivo: float
    cuota: float
    demanda: float
    ingresos: float
    costes_totales: float
    beneficio: float
    margen_unitario: float


class SimuladorOligopolioApp:
    """Aplicación principal con lógica de simulación y visualización."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Simulador de oligopolio fast food - Microeconomía")
        self.root.geometry("1360x860")

        # Tema visual sencillo y profesional
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"))

        # Variables de interfaz para estrategias de cada empresa
        self.empresa_vars: Dict[str, Dict[str, tk.DoubleVar]] = {}
        self.pref_vars: Dict[str, tk.DoubleVar] = {}

        self._construir_ui()
        self._cargar_escenario("base")
        self.simular_mercado()

    # -----------------------
    # Construcción de interfaz
    # -----------------------
    def _construir_ui(self) -> None:
        """Crea la interfaz completa en pestañas."""
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True)

        tab_sim = ttk.Frame(notebook, padding=10)
        tab_teoria = ttk.Frame(notebook, padding=14)
        notebook.add(tab_sim, text="Simulador")
        notebook.add(tab_teoria, text="Teoría económica del modelo")

        self._crear_tab_simulador(tab_sim)
        self._crear_tab_teoria(tab_teoria)

    def _crear_tab_simulador(self, parent: ttk.Frame) -> None:
        """Crea la pestaña de simulación con paneles de control y gráficos."""
        top = ttk.Label(
            parent,
            text="Simulador de competencia oligopolística: McDonald's vs Burger King vs KFC",
            font=("Segoe UI", 14, "bold"),
        )
        top.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        left_panel = ttk.Frame(parent)
        left_panel.grid(row=1, column=0, sticky="nsw")

        right_panel = ttk.Frame(parent)
        right_panel.grid(row=1, column=1, sticky="nsew", padx=(12, 0))

        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(1, weight=1)

        # Paneles de empresas
        for idx, nombre in enumerate(EMPRESAS):
            marco = ttk.LabelFrame(left_panel, text=nombre, padding=8)
            marco.grid(row=idx, column=0, sticky="ew", pady=4)
            self.empresa_vars[nombre] = self._crear_controles_empresa(marco)

        # Panel global de preferencias
        pref_frame = ttk.LabelFrame(left_panel, text="Preferencias del consumidor", padding=8)
        pref_frame.grid(row=3, column=0, sticky="ew", pady=(8, 4))
        self.pref_vars = self._crear_controles_preferencias(pref_frame)

        # Botones de escenarios y simulación
        btn_frame = ttk.LabelFrame(left_panel, text="Escenarios predefinidos", padding=8)
        btn_frame.grid(row=4, column=0, sticky="ew", pady=(8, 4))

        ttk.Button(btn_frame, text="Guerra de precios", command=lambda: self._aplicar_escenario_y_simular("guerra_precios")).grid(row=0, column=0, sticky="ew", pady=2)
        ttk.Button(btn_frame, text="Diferenciación", command=lambda: self._aplicar_escenario_y_simular("diferenciacion")).grid(row=1, column=0, sticky="ew", pady=2)
        ttk.Button(btn_frame, text="Liderazgo McDonald's", command=lambda: self._aplicar_escenario_y_simular("liderazgo_mcd")).grid(row=2, column=0, sticky="ew", pady=2)
        ttk.Button(btn_frame, text="Expansión agresiva", command=lambda: self._aplicar_escenario_y_simular("expansion_agresiva")).grid(row=3, column=0, sticky="ew", pady=2)
        ttk.Button(btn_frame, text="Escenario base", command=lambda: self._aplicar_escenario_y_simular("base")).grid(row=4, column=0, sticky="ew", pady=2)

        ttk.Button(left_panel, text="Simular mercado", command=self.simular_mercado).grid(
            row=5, column=0, sticky="ew", pady=(10, 0)
        )

        # Área de resultados numéricos y explicación automática
        results_frame = ttk.LabelFrame(right_panel, text="Resultados del mercado", padding=8)
        results_frame.pack(fill="x")
        self.resultado_text = tk.Text(results_frame, height=13, wrap="word", font=("Consolas", 10))
        self.resultado_text.pack(fill="x")

        interpret_frame = ttk.LabelFrame(right_panel, text="Interpretación automática", padding=8)
        interpret_frame.pack(fill="x", pady=(8, 0))
        self.interpret_text = tk.Text(interpret_frame, height=6, wrap="word", font=("Segoe UI", 10))
        self.interpret_text.pack(fill="x")

        # Gráficos integrados con Canvas de Tkinter (sin dependencias externas)
        graph_frame = ttk.LabelFrame(right_panel, text="Visualizaciones", padding=8)
        graph_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.canvas = tk.Canvas(graph_frame, bg="#f8f9fb", height=360)
        self.canvas.pack(fill="both", expand=True)

    def _crear_tab_teoria(self, parent: ttk.Frame) -> None:
        """Crea la sección educativa con explicación del modelo económico."""
        contenido = (
            "1) ¿Qué es un oligopolio?\n"
            "Un oligopolio es una estructura de mercado con pocas empresas grandes."
            " Cada empresa tiene poder de mercado, pero debe anticipar la reacción de las rivales.\n\n"
            "2) Interdependencia estratégica\n"
            "Las decisiones de precio, publicidad, calidad y expansión de una firma afectan"
            " la demanda de las demás. Por eso no se decide en aislamiento.\n\n"
            "3) Modelo logit de elección del consumidor\n"
            "Para cada empresa i se construye un índice de atractivo:\n"
            "Ai = α·Calidad_i + β·Publicidad_i + γ·Cobertura_i + δ·Rapidez_i − λ·Precio_i\n"
            "La cuota se calcula con: cuota_i = exp(Ai) / Σexp(Aj).\n"
            "Así, pequeñas ventajas competitivas pueden traducirse en cambios de cuota.\n\n"
            "4) Simplificaciones del simulador\n"
            "- Demanda total fija (1.000.000 consumidores).\n"
            "- Costes representados con una función didáctica (variables + publicidad + cobertura + fijo).\n"
            "- No incluye dinámicas temporales, restricciones de capacidad o regulación.\n\n"
            "Este simulador sirve para visualizar intuiciones microeconómicas, no como predicción exacta."
        )
        ttk.Label(parent, text="Teoría económica del modelo", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        txt = tk.Text(parent, wrap="word", font=("Segoe UI", 11), height=27)
        txt.pack(fill="both", expand=True, pady=(10, 0))
        txt.insert("1.0", contenido)
        txt.configure(state="disabled")

    def _crear_controles_empresa(self, parent: ttk.LabelFrame) -> Dict[str, tk.DoubleVar]:
        """Construye sliders para las variables estratégicas de una empresa."""
        cfg = {
            "precio": (5.0, 12.0, 8.0, "Precio medio menú (€)"),
            "publicidad": (0.0, 100.0, 50.0, "Publicidad / marketing"),
            "calidad": (1.0, 10.0, 7.0, "Calidad percibida"),
            "cobertura": (1.0, 10.0, 6.0, "Cobertura locales"),
            "rapidez": (1.0, 10.0, 6.5, "Rapidez servicio"),
            "coste_variable_unitario": (2.0, 6.0, 3.8, "Coste variable unitario (€)"),
        }

        vars_out: Dict[str, tk.DoubleVar] = {}
        for r, (clave, (vmin, vmax, inicial, etiqueta)) in enumerate(cfg.items()):
            var = tk.DoubleVar(value=inicial)
            vars_out[clave] = var
            ttk.Label(parent, text=etiqueta).grid(row=r, column=0, sticky="w")
            scale = ttk.Scale(parent, from_=vmin, to=vmax, orient="horizontal", variable=var)
            scale.grid(row=r, column=1, sticky="ew", padx=6)
            valor = ttk.Label(parent, width=6)
            valor.grid(row=r, column=2, sticky="e")
            var.trace_add("write", lambda *_args, v=var, lbl=valor: lbl.config(text=f"{v.get():.2f}"))
            valor.config(text=f"{var.get():.2f}")

        parent.columnconfigure(1, weight=1)
        return vars_out

    def _crear_controles_preferencias(self, parent: ttk.LabelFrame) -> Dict[str, tk.DoubleVar]:
        """Construye sliders de pesos de preferencias del consumidor."""
        etiquetas = {
            "precio": "Importancia del precio (λ)",
            "calidad": "Importancia de la calidad (α)",
            "publicidad": "Importancia de publicidad (β)",
            "cobertura": "Importancia de cobertura (γ)",
            "rapidez": "Importancia de rapidez (δ)",
        }
        defaults = {"precio": 0.38, "calidad": 0.24, "publicidad": 0.12, "cobertura": 0.14, "rapidez": 0.12}

        vars_out: Dict[str, tk.DoubleVar] = {}
        for r, key in enumerate(["precio", "calidad", "publicidad", "cobertura", "rapidez"]):
            var = tk.DoubleVar(value=defaults[key])
            vars_out[key] = var
            ttk.Label(parent, text=etiquetas[key]).grid(row=r, column=0, sticky="w")
            scale = ttk.Scale(parent, from_=0.05, to=0.7, orient="horizontal", variable=var)
            scale.grid(row=r, column=1, sticky="ew", padx=6)
            valor = ttk.Label(parent, width=5)
            valor.grid(row=r, column=2, sticky="e")
            var.trace_add("write", lambda *_args, v=var, lbl=valor: lbl.config(text=f"{v.get():.2f}"))
            valor.config(text=f"{var.get():.2f}")

        parent.columnconfigure(1, weight=1)
        return vars_out

    # -----------------------
    # Escenarios
    # -----------------------
    def _aplicar_escenario_y_simular(self, nombre: str) -> None:
        self._cargar_escenario(nombre)
        self.simular_mercado()

    def _cargar_escenario(self, nombre: str) -> None:
        """Carga valores de sliders para un escenario predefinido."""
        escenarios: Dict[str, Dict[str, Dict[str, float]]] = {
            "base": {
                "McDonald's": {"precio": 8.8, "publicidad": 75, "calidad": 8, "cobertura": 9, "rapidez": 7.5, "coste_variable_unitario": 4.1},
                "Burger King": {"precio": 8.3, "publicidad": 62, "calidad": 7.4, "cobertura": 7.8, "rapidez": 6.8, "coste_variable_unitario": 3.9},
                "KFC": {"precio": 8.1, "publicidad": 50, "calidad": 7.1, "cobertura": 6.7, "rapidez": 6.2, "coste_variable_unitario": 3.8},
            },
            "guerra_precios": {
                "McDonald's": {"precio": 6.2, "publicidad": 60, "calidad": 7.6, "cobertura": 9, "rapidez": 7.2, "coste_variable_unitario": 4.0},
                "Burger King": {"precio": 6.0, "publicidad": 52, "calidad": 7.2, "cobertura": 7.5, "rapidez": 6.6, "coste_variable_unitario": 3.8},
                "KFC": {"precio": 5.9, "publicidad": 45, "calidad": 6.8, "cobertura": 6.5, "rapidez": 6.0, "coste_variable_unitario": 3.7},
            },
            "diferenciacion": {
                "McDonald's": {"precio": 10.5, "publicidad": 85, "calidad": 9.2, "cobertura": 9, "rapidez": 8.1, "coste_variable_unitario": 4.8},
                "Burger King": {"precio": 9.8, "publicidad": 76, "calidad": 8.7, "cobertura": 8, "rapidez": 7.4, "coste_variable_unitario": 4.5},
                "KFC": {"precio": 9.6, "publicidad": 72, "calidad": 8.8, "cobertura": 7.2, "rapidez": 6.8, "coste_variable_unitario": 4.4},
            },
            "liderazgo_mcd": {
                "McDonald's": {"precio": 8.9, "publicidad": 95, "calidad": 9.4, "cobertura": 10, "rapidez": 8.5, "coste_variable_unitario": 4.3},
                "Burger King": {"precio": 8.4, "publicidad": 55, "calidad": 7.2, "cobertura": 7.4, "rapidez": 6.6, "coste_variable_unitario": 3.9},
                "KFC": {"precio": 8.2, "publicidad": 48, "calidad": 7.0, "cobertura": 6.5, "rapidez": 6.1, "coste_variable_unitario": 3.8},
            },
            "expansion_agresiva": {
                "McDonald's": {"precio": 8.7, "publicidad": 78, "calidad": 8.0, "cobertura": 10, "rapidez": 7.4, "coste_variable_unitario": 4.1},
                "Burger King": {"precio": 8.2, "publicidad": 65, "calidad": 7.4, "cobertura": 9.8, "rapidez": 6.9, "coste_variable_unitario": 3.9},
                "KFC": {"precio": 8.0, "publicidad": 58, "calidad": 7.2, "cobertura": 9.4, "rapidez": 6.5, "coste_variable_unitario": 3.8},
            },
        }

        for empresa, variables in escenarios[nombre].items():
            for clave, valor in variables.items():
                self.empresa_vars[empresa][clave].set(valor)

    # -----------------------
    # Simulación económica
    # -----------------------
    def _leer_estrategias(self) -> Dict[str, EstrategiaEmpresa]:
        """Lee el estado actual de los sliders y lo convierte a dataclasses."""
        estrategias = {}
        for empresa in EMPRESAS:
            v = self.empresa_vars[empresa]
            estrategias[empresa] = EstrategiaEmpresa(
                precio=v["precio"].get(),
                publicidad=v["publicidad"].get(),
                calidad=v["calidad"].get(),
                cobertura=v["cobertura"].get(),
                rapidez=v["rapidez"].get(),
                coste_variable_unitario=v["coste_variable_unitario"].get(),
            )
        return estrategias

    def _pesos_preferencias(self) -> Dict[str, float]:
        """Obtiene los pesos de preferencias (α, β, γ, δ, λ) de consumidores."""
        return {k: v.get() for k, v in self.pref_vars.items()}

    def _calcular_resultados(self, estrategias: Dict[str, EstrategiaEmpresa], pesos: Dict[str, float]) -> Dict[str, ResultadoEmpresa]:
        """Calcula atractivo, cuota logit, demanda, ingresos, costes y beneficio."""
        atractivos: Dict[str, float] = {}

        for emp, e in estrategias.items():
            # Escalamos publicidad para mantener magnitudes similares a otras variables
            publicidad_esc = e.publicidad / 10.0
            a_i = (
                pesos["calidad"] * e.calidad
                + pesos["publicidad"] * publicidad_esc
                + pesos["cobertura"] * e.cobertura
                + pesos["rapidez"] * e.rapidez
                - pesos["precio"] * e.precio
            )
            atractivos[emp] = a_i

        # Softmax estable numéricamente para el logit sin NumPy
        a_vals = [atractivos[e] for e in EMPRESAS]
        a_max = max(a_vals)
        exp_vals = [math.exp(a - a_max) for a in a_vals]
        suma_exp = sum(exp_vals)
        cuotas = [ev / suma_exp for ev in exp_vals]

        resultados: Dict[str, ResultadoEmpresa] = {}
        for i, emp in enumerate(EMPRESAS):
            e = estrategias[emp]
            cuota = float(cuotas[i])
            demanda = TOTAL_DEMANDA * cuota
            ingresos = e.precio * demanda
            coste_variable = e.coste_variable_unitario * demanda
            coste_publicidad = COSTE_PUBLICIDAD_FACTOR * (e.publicidad / 10.0) ** 1.15
            coste_cobertura = COSTE_COBERTURA_FACTOR * e.cobertura
            costes_totales = coste_variable + coste_publicidad + coste_cobertura + COSTE_FIJO_BASE[emp]
            beneficio = ingresos - costes_totales
            margen_unitario = e.precio - e.coste_variable_unitario

            resultados[emp] = ResultadoEmpresa(
                atractivo=atractivos[emp],
                cuota=cuota,
                demanda=demanda,
                ingresos=ingresos,
                costes_totales=costes_totales,
                beneficio=beneficio,
                margen_unitario=margen_unitario,
            )

        return resultados

    def simular_mercado(self) -> None:
        """Ejecuta una simulación completa y actualiza texto y gráficos."""
        estrategias = self._leer_estrategias()
        pesos = self._pesos_preferencias()
        resultados = self._calcular_resultados(estrategias, pesos)

        self._actualizar_panel_resultados(resultados)
        self._actualizar_interpretacion(resultados, estrategias)
        self._actualizar_graficos(resultados, estrategias)

    # -----------------------
    # Renderizado de resultados
    # -----------------------
    def _actualizar_panel_resultados(self, resultados: Dict[str, ResultadoEmpresa]) -> None:
        """Muestra tabla de resultados de cada empresa en formato texto."""
        self.resultado_text.configure(state="normal")
        self.resultado_text.delete("1.0", tk.END)

        header = (
            f"{'Empresa':<14}{'Cuota':>9}{'Demanda':>13}{'Ingresos (€)':>16}"
            f"{'Costes tot. (€)':>16}{'Beneficio (€)':>16}{'Margen u.':>11}\n"
        )
        self.resultado_text.insert(tk.END, header)
        self.resultado_text.insert(tk.END, "-" * 97 + "\n")

        for emp in EMPRESAS:
            r = resultados[emp]
            linea = (
                f"{emp:<14}{r.cuota*100:>8.2f}%{r.demanda:>13,.0f}{r.ingresos:>16,.0f}"
                f"{r.costes_totales:>16,.0f}{r.beneficio:>16,.0f}{r.margen_unitario:>11.2f}\n"
            )
            self.resultado_text.insert(tk.END, linea)

        self.resultado_text.insert(tk.END, "\nDemanda total del mercado: 1,000,000 consumidores.\n")
        self.resultado_text.insert(tk.END, "Modelo de cuota: logit multinomial con interdependencia estratégica.\n")
        self.resultado_text.configure(state="disabled")

    def _actualizar_interpretacion(
        self,
        resultados: Dict[str, ResultadoEmpresa],
        estrategias: Dict[str, EstrategiaEmpresa],
    ) -> None:
        """Genera una interpretación automática educativa de la simulación."""
        cuotas = {e: resultados[e].cuota for e in EMPRESAS}
        beneficios = {e: resultados[e].beneficio for e in EMPRESAS}

        lider_cuota = max(cuotas, key=cuotas.get)
        lider_beneficio = max(beneficios, key=beneficios.get)
        peor_beneficio = min(beneficios, key=beneficios.get)

        hhi = sum((q * 100) ** 2 for q in cuotas.values())
        if hhi < 1500:
            concentracion = "baja"
        elif hhi < 2500:
            concentracion = "moderada"
        else:
            concentracion = "alta"

        alertas = []
        for empresa in EMPRESAS:
            margen = resultados[empresa].margen_unitario
            if margen < 2.0 and resultados[empresa].beneficio < 0:
                alertas.append(f"{empresa} presenta margen unitario bajo y pérdidas; su estrategia de precios puede ser agresiva en exceso.")

        texto = (
            f"• {lider_cuota} lidera la cuota de mercado con {cuotas[lider_cuota]*100:.2f}% y muestra ventaja competitiva en el índice de atractivo.\n"
            f"• La empresa con mayor beneficio es {lider_beneficio} ({beneficios[lider_beneficio]:,.0f} €).\n"
            f"• El índice HHI estimado es {hhi:.0f}, lo que sugiere concentración {concentracion} del mercado.\n"
            f"• {peor_beneficio} obtiene el peor resultado de beneficio; revisar su combinación precio-calidad-publicidad.\n"
        )

        if alertas:
            texto += "• Alertas estratégicas: " + " ".join(alertas)
        else:
            texto += "• No se detectan señales extremas de guerra de precios con pérdidas generalizadas."

        self.interpret_text.configure(state="normal")
        self.interpret_text.delete("1.0", tk.END)
        self.interpret_text.insert(tk.END, texto)
        self.interpret_text.configure(state="disabled")

        # Referencia para static analyzers: usamos estrategias para mantener trazabilidad
        _ = estrategias

    def _actualizar_graficos(
        self,
        resultados: Dict[str, ResultadoEmpresa],
        estrategias: Dict[str, EstrategiaEmpresa],
    ) -> None:
        """Actualiza los tres gráficos solicitados usando dibujo vectorial en Canvas."""
        self.canvas.delete("all")
        self.canvas.update_idletasks()

        w = max(self.canvas.winfo_width(), 960)
        h = max(self.canvas.winfo_height(), 360)
        seccion = w / 3
        colores = ["#d32f2f", "#ff9800", "#1976d2"]

        # 1) Cuotas de mercado
        x0 = 10
        self.canvas.create_text(x0 + seccion / 2, 20, text="Cuotas de mercado (%)", font=("Segoe UI", 10, "bold"))
        cuotas = [resultados[e].cuota * 100 for e in EMPRESAS]
        y_base = h - 45
        max_cuota = max(50.0, max(cuotas))
        for i, emp in enumerate(EMPRESAS):
            bar_w = 50
            x_left = x0 + 35 + i * 90
            y_top = y_base - (cuotas[i] / max_cuota) * 220
            self.canvas.create_rectangle(x_left, y_top, x_left + bar_w, y_base, fill=colores[i], outline="")
            self.canvas.create_text(x_left + bar_w / 2, y_top - 10, text=f"{cuotas[i]:.1f}%", font=("Segoe UI", 8))
            self.canvas.create_text(x_left + bar_w / 2, y_base + 15, text=emp, font=("Segoe UI", 8), angle=15)

        # 2) Beneficios
        x1 = seccion + 10
        self.canvas.create_text(x1 + seccion / 2, 20, text="Beneficios (millones €)", font=("Segoe UI", 10, "bold"))
        beneficios_m = [resultados[e].beneficio / 1_000_000 for e in EMPRESAS]
        max_abs = max(1.0, max(abs(v) for v in beneficios_m))
        eje = y_base - 110
        self.canvas.create_line(x1 + 25, eje, x1 + seccion - 25, eje, fill="#444", width=1)
        for i, emp in enumerate(EMPRESAS):
            bar_w = 50
            x_left = x1 + 35 + i * 90
            altura = (beneficios_m[i] / max_abs) * 95
            y_top = eje - altura
            self.canvas.create_rectangle(x_left, min(y_top, eje), x_left + bar_w, max(y_top, eje), fill=colores[i], outline="")
            self.canvas.create_text(x_left + bar_w / 2, y_top - 10 if y_top < eje else y_top + 12, text=f"{beneficios_m[i]:.2f}", font=("Segoe UI", 8))
            self.canvas.create_text(x_left + bar_w / 2, y_base + 15, text=emp, font=("Segoe UI", 8), angle=15)

        # 3) Posicionamiento precio vs calidad
        x2 = 2 * seccion + 10
        self.canvas.create_text(x2 + seccion / 2, 20, text="Precio vs calidad", font=("Segoe UI", 10, "bold"))
        chart_l, chart_r = x2 + 30, x2 + seccion - 20
        chart_t, chart_b = 45, y_base
        self.canvas.create_rectangle(chart_l, chart_t, chart_r, chart_b, outline="#777")
        self.canvas.create_text((chart_l + chart_r) / 2, chart_b + 18, text="Precio (€)", font=("Segoe UI", 8))
        self.canvas.create_text(chart_l - 18, (chart_t + chart_b) / 2, text="Calidad", font=("Segoe UI", 8), angle=90)

        for i, emp in enumerate(EMPRESAS):
            precio = estrategias[emp].precio
            calidad = estrategias[emp].calidad
            x = chart_l + ((precio - 5) / 7) * (chart_r - chart_l)
            y = chart_b - ((calidad - 1) / 9) * (chart_b - chart_t)
            r = 6 + resultados[emp].cuota * 18
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=colores[i], outline="")
            self.canvas.create_text(x + 6, y - 10, text=emp, anchor="w", font=("Segoe UI", 8))


def main() -> None:
    """Punto de entrada principal del programa."""
    root = tk.Tk()
    app = SimuladorOligopolioApp(root)
    root.mainloop()

    # Referencia explícita para evitar advertencias de variable no usada
    _ = app


if __name__ == "__main__":
    main()
