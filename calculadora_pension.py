
import tkinter as tk
from tkinter import ttk, messagebox

# -----------------------
# Parámetros / supuestos
# -----------------------
LEGAL_AGE_DEFAULT = 66 + 8/12.0   # 66 años y 8 meses = 66.666...
LEGAL_AGE_LONG_CAREER = 65        # si cotizados >= umbral
LONG_CAREER_THRESHOLD = 38.0      # años para poder jubilarse a 65 (simplificado)
# Reducciones por mes anticipado (valores didácticos / aproximados)
REDUCTION_VOLUNTARY_PER_MONTH = 0.0025   # 0.25% por mes (≈3% anual) -> voluntaria (estimación educativa)
REDUCTION_INVOLUNTARY_PER_MONTH = 0.00125  # 0.125% por mes (≈1.5% anual) -> involuntaria (estimación educativa)


# -----------------------
# Lógica de cálculo
# -----------------------
def calcular_base_reg(sum_bases=None, avg_base=None):
    """
    Calcula la base reguladora.
    - Si se pasa sum_bases: se interpreta como sumatorio de los últimos 300 meses -> divide por 350.
    - Si se pasa avg_base: se interpreta como media mensual de las bases de cotización de los últimos 25 años
      (25 años * 12 = 300 meses). En ese caso la base_reg = (avg_base * 300) / 350 = avg_base * (300/350).
    """
    if sum_bases is not None:
        return sum_bases / 350.0
    if avg_base is not None:
        return avg_base * (300.0 / 350.0)
    return 0.0


def porcentaje_por_anos(years_cotizados):
    """
    Calcula el porcentaje de la base reguladora según años cotizados (modelo 2025 - simplificado).
    - 15 años -> 50%
    - Incremento por mes: primeros 49 meses adicionales: 0.21%/mes; resto 0.19%/mes.
    - Tope: 100% a 36.5 años (36 años y 6 meses).
    """
    if years_cotizados < 15:
        return 0.0  # no derecho (según supuestos)
    pct = 0.50  # 50% con 15 años
    meses_extras = max(0, int(round((years_cotizados - 15.0) * 12)))
    m1 = min(49, meses_extras)
    m2 = max(0, meses_extras - 49)
    pct += m1 * 0.0021  # 0.21% = 0.0021 por mes
    pct += m2 * 0.0019  # 0.19% = 0.0019 por mes
    pct = min(pct, 1.0)
    return pct


def edad_legal_aplicable(years_cotizados):
    """
    Calcula la edad legal de jubilación aplicable según años cotizados (versión simplificada).
    Si has cotizado >= LONG_CAREER_THRESHOLD, se permite edad legal más baja (65).
    """
    return LEGAL_AGE_LONG_CAREER if years_cotizados >= LONG_CAREER_THRESHOLD else LEGAL_AGE_DEFAULT


def calcular_pension(sum_bases, avg_base, years_cotizados, edad_al_jubilarse, tipo_anticipada):
    """
    Calcula la pensión mensual estimada.
    - sum_bases: float o None
    - avg_base: float o None
    - years_cotizados: float
    - edad_al_jubilarse: float
    - tipo_anticipada: "Ninguna", "Voluntaria", "Involuntaria"
    """
    # 1) Base reguladora
    base_reg = calcular_base_reg(sum_bases=sum_bases, avg_base=avg_base)

    # 2) Porcentaje por años cotizados
    pct = porcentaje_por_anos(years_cotizados)
    if pct == 0.0:
        return {"error": "No alcanza los 15 años mínimos de cotización. No hay derecho a pensión contributiva."}

    pension_bruta = base_reg * pct

    # 3) Verificar si existe jubilación anticipada
    leg_age = edad_legal_aplicable(years_cotizados)
    months_early = 0
    reduction = 0.0
    pension_final = pension_bruta

    if edad_al_jubilarse < leg_age:
        months_early = int(round((leg_age - edad_al_jubilarse) * 12))
        if tipo_anticipada == "Voluntaria":
            reduction = months_early * REDUCTION_VOLUNTARY_PER_MONTH
        elif tipo_anticipada == "Involuntaria":
            reduction = months_early * REDUCTION_INVOLUNTARY_PER_MONTH
        else:
            reduction = months_early * REDUCTION_VOLUNTARY_PER_MONTH  # si no especificado, tratamos como voluntaria

        # no reducir más del 50% (seguridad)
        reduction = min(reduction, 0.5)
        pension_final = pension_bruta * max(0.0, 1.0 - reduction)

    # Resultado con desglose
    return {
        "base_reg": base_reg,
        "pct": pct,
        "pension_bruta": pension_bruta,
        "months_early": months_early,
        "reduction": reduction,
        "pension_final": pension_final,
        "leg_age": leg_age
    }


# -----------------------
# Interfaz gráfica (tkinter)
# -----------------------
class PensionApp:
    def __init__(self, root):
        self.root = root
        root.title("Estimador de Pensión - Versión educativa")
        root.resizable(False, False)

        style = ttk.Style()
        style.theme_use('clam')

        main = ttk.Frame(root, padding=(12, 12, 12, 12))
        main.grid(row=0, column=0, sticky="NSEW")

        # Título
        title = ttk.Label(main, text="Estimador de Pensión de Jubilación (estimación)", font=("Segoe UI", 14, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=(0, 8))

        # Explicación corta
        intro = ttk.Label(main, text="Introduce tus datos. Resultado: estimación mensual (no oficial).", wraplength=520)
        intro.grid(row=1, column=0, columnspan=3, pady=(0, 10))

        # --- Inputs ---
        # Método para introducir bases: suma últimos 300 meses o base media
        method_frame = ttk.LabelFrame(main, text="Datos de bases de cotización", padding=8)
        method_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=6)

        self.method_var = tk.StringVar(value="avg")
        r1 = ttk.Radiobutton(method_frame, text="Media mensual (últimos 25 años) → más fácil", variable=self.method_var, value="avg", command=self._toggle_base_inputs)
        r1.grid(row=0, column=0, sticky="w", padx=4, pady=2)
        r2 = ttk.Radiobutton(method_frame, text="Suma de las últimas 300 bases (opcional)", variable=self.method_var, value="sum", command=self._toggle_base_inputs)
        r2.grid(row=1, column=0, sticky="w", padx=4, pady=2)

        ttk.Label(method_frame, text="Media mensual (€):").grid(row=0, column=1, padx=6, sticky="e")
        self.avg_entry = ttk.Entry(method_frame, width=14)
        self.avg_entry.grid(row=0, column=2, padx=6, sticky="w")
        self.avg_entry.insert(0, "1500")

        ttk.Label(method_frame, text="Suma 300 meses (€):").grid(row=1, column=1, padx=6, sticky="e")
        self.sum_entry = ttk.Entry(method_frame, width=14)
        self.sum_entry.grid(row=1, column=2, padx=6, sticky="w")
        self.sum_entry.insert(0, "")

        # Years cotizados, edad, tipo anticipada
        datos_frame = ttk.LabelFrame(main, text="Datos personales y cotización", padding=8)
        datos_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=6)

        ttk.Label(datos_frame, text="Años cotizados (decimales ok):").grid(row=0, column=0, sticky="e", padx=6)
        self.years_entry = ttk.Entry(datos_frame, width=10)
        self.years_entry.grid(row=0, column=1, padx=6, sticky="w")
        self.years_entry.insert(0, "30")

        ttk.Label(datos_frame, text="Edad al jubilarse (años):").grid(row=1, column=0, sticky="e", padx=6)
        self.age_entry = ttk.Entry(datos_frame, width=10)
        self.age_entry.grid(row=1, column=1, padx=6, sticky="w")
        self.age_entry.insert(0, "65")

        ttk.Label(datos_frame, text="Tipo de jubilación anticipada:").grid(row=2, column=0, sticky="e", padx=6)
        self.anticipo_var = tk.StringVar(value="Ninguna")
        anticipo_box = ttk.Combobox(datos_frame, textvariable=self.anticipo_var, values=["Ninguna", "Voluntaria", "Involuntaria"], state="readonly", width=12)
        anticipo_box.grid(row=2, column=1, padx=6, sticky="w")

        # Botón calcular
        calc_btn = ttk.Button(main, text="Calcular pensión estimada", command=self.on_calcular)
        calc_btn.grid(row=4, column=0, columnspan=3, pady=(8, 6))

        # Salida / resultado
        result_frame = ttk.LabelFrame(main, text="Resultado (estimación)", padding=8)
        result_frame.grid(row=5, column=0, columnspan=3, sticky="ew", pady=6)

        self.result_text = tk.Text(result_frame, width=68, height=10, wrap="word", padx=6, pady=6)
        self.result_text.grid(row=0, column=0)
        self.result_text.insert("1.0", "Pulsa 'Calcular pensión estimada' para ver el resultado y desglose aquí.")
        self.result_text.config(state="disabled")

        # Nota / disclaimer
        note = ttk.Label(main, text="Nota: esta herramienta es INFORMATIVA y simplificada. Para cálculo oficial use la web de la Seguridad Social.", foreground="gray", wraplength=520)
        note.grid(row=6, column=0, columnspan=3, pady=(4, 0))

        self._toggle_base_inputs()

    def _toggle_base_inputs(self):
        # Habilita/deshabilita campos según método
        if self.method_var.get() == "avg":
            self.avg_entry.config(state="normal")
            self.sum_entry.config(state="disabled")
        else:
            self.avg_entry.config(state="disabled")
            self.sum_entry.config(state="normal")

    def on_calcular(self):
        # Leer entradas con validación simple
        try:
            years = float(self.years_entry.get())
            age = float(self.age_entry.get())
        except Exception:
            messagebox.showerror("Error", "Introduce números válidos en años cotizados y edad.")
            return

        sum_bases = None
        avg_base = None
        if self.method_var.get() == "avg":
            try:
                avg_base = float(self.avg_entry.get())
            except Exception:
                messagebox.showerror("Error", "Introduce un número válido para la media mensual.")
                return
        else:
            try:
                s = self.sum_entry.get().strip()
                if s == "":
                    messagebox.showerror("Error", "Introduce la suma de las 300 bases o selecciona la media.")
                    return
                sum_bases = float(s)
            except Exception:
                messagebox.showerror("Error", "Introduce un número válido para la suma de las 300 bases.")
                return

        tipo = self.anticipo_var.get()

        # Llamada a la lógica de cálculo
        res = calcular_pension(sum_bases=sum_bases, avg_base=avg_base,
                               years_cotizados=years, edad_al_jubilarse=age, tipo_anticipada=tipo)

        # Mostrar resultado
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", tk.END)

        if "error" in res:
            self.result_text.insert(tk.END, "ERROR: " + res["error"])
            self.result_text.config(state="disabled")
            return

        # Formateo legible
        self.result_text.insert(tk.END, f"Base reguladora estimada: {res['base_reg']:.2f} €/mes\n")
        self.result_text.insert(tk.END, f"Porcentaje por años cotizados: {res['pct']*100:.2f} %\n")
        self.result_text.insert(tk.END, f"Pensión bruta (sin penalizaciones): {res['pension_bruta']:.2f} €/mes\n\n")

        if res["months_early"] > 0:
            self.result_text.insert(tk.END, f"Jubilación anticipada detectada: {res['months_early']} mes(es) antes de la edad legal ({res['leg_age']:.2f} años).\n")
            self.result_text.insert(tk.END, f"Tipo de anticipo: {tipo}\n")
            self.result_text.insert(tk.END, f"Reducción aplicada: {res['reduction']*100:.2f} % sobre la pensión bruta\n")
            self.result_text.insert(tk.END, f"Pensión final estimada: {res['pension_final']:.2f} €/mes\n")
        else:
            self.result_text.insert(tk.END, "No hay jubilación anticipada detectada.\n")
            self.result_text.insert(tk.END, f"Pensión final estimada: {res['pension_final']:.2f} €/mes\n")

        # Añadir disclaimer corto y recomendaciones
        self.result_text.insert(tk.END, "\n-- Comentarios --\n")
        self.result_text.insert(tk.END, "1) Esta es una estimación didáctica. La corrección por inflación (actualización de bases) no está implementada.\n")
        self.result_text.insert(tk.END, "2) Para casos reales consulta la calculadora oficial de la Seguridad Social o a un técnico laboral.\n")

        self.result_text.config(state="disabled")


# -----------------------
# Ejecutar la app
# -----------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = PensionApp(root)
    root.mainloop()
