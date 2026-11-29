"""Explicación de respaldo, sin IA: une las señales del modelo en una historia corta con reglas fijas.

Se muestra cuando el asistente no está disponible (sin clave, sin saldo o sin conexión), así que tiene que leerse bien
por sí sola. Solo usa datos que ya están en el contrato y en sus razones; describe el contrato y el vehículo.
"""


def _cifra(x, decimales=0) -> str:
    return f"{x:.{decimales}f}".replace(".", ",") if decimales else str(round(x))


def _cuotas(numeros: list[int]) -> str:
    numeros = numeros[:2]
    if not numeros:
        return "las próximas cuotas"
    return f"la cuota {numeros[0]}" if len(numeros) == 1 else f"las cuotas {numeros[0]} y {numeros[1]}"


def _mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def explicar(contrato: dict, razones: list[dict]) -> str:
    v = {r["variable"]: r.get("valor") for r in razones}
    sube = [r for r in razones if r.get("sentido") == "sube"]
    proximas = _cuotas(contrato.get("cuotas_por_vencer") or [])
    vencida = contrato.get("cuota_vencida")
    sin_senal = int(v.get("sin_senal") or 0)
    nota_gps = (f" Hubo {sin_senal} {'semana' if sin_senal == 1 else 'semanas'} sin señal GPS, lo que no indica que el vehículo "
                "estuvo parado.") if sin_senal else ""

    # Hechos de pagos, del más fuerte al más débil
    pagos = []
    if vencida and vencida.get("estado") == "fraccionada_en_curso":
        pagos.append(f"tiene una cuota en plan de pagos con saldo pendiente desde hace {vencida['dias']} días")
    elif vencida:
        n_venc = int(v.get("cuotas_vencidas") or 1)
        pagos.append(f"ya tiene {'una cuota vencida' if n_venc == 1 else f'{n_venc} cuotas vencidas'} sin pagar"
                     f"{'' if n_venc == 1 else ', la más antigua'} hace {vencida['dias']} días")
    if v.get("tendencia"):
        pagos.append(f"las cuotas se pagan cada vez con más atraso (las últimas 3, con {_cifra(v['tendencia'])} días en promedio)")
    elif v.get("n_atraso_7"):
        n = int(v["n_atraso_7"])
        pagos.append(f"{'una cuota se pagó' if n == 1 else f'{n} cuotas se pagaron'} con 7 días o más de atraso")
    if "dificultad" in v and not (vencida and vencida.get("estado") == "fraccionada_en_curso"):
        pagos.append("ya tuvo una cuota refinanciada o en plan de pagos")
    if not pagos and any(r["variable"] == "atraso_promedio" for r in sube):
        pagos.append(f"las cuotas se pagan con {_cifra(v['atraso_promedio'], 1)} días de atraso en promedio")

    caida = v.get("caida_uso") or 0
    vehiculo = f"el vehículo trabaja {round(caida * 100)} % menos de lo normal en las últimas 2 semanas" if caida else ""

    if not sube:
        texto = "El contrato no muestra señales de riesgo: las cuotas se pagan a tiempo o con poco atraso."
        if v.get("adelantada"):
            texto += " Incluso ya se adelantó el pago de una cuota del periodo."
        return texto + nota_gps

    if not pagos and not vehiculo:   # razones con nombres que estas reglas no conocen: se usan tal cual
        texto = f"{sube[0]['texto']}."
        if len(sube) > 1:
            texto += f" Además, {sube[1]['texto'][:1].lower() + sube[1]['texto'][1:]}."
        return texto + nota_gps

    # Primera frase: hasta 2 hechos (1 de pagos si también hay señal del vehículo)
    hechos = pagos[:1] if vehiculo else pagos[:2]
    primera = " y ".join(hechos)
    if vehiculo:
        primera = f"{primera}, y además {vehiculo}" if primera else vehiculo
    texto = _mayuscula(primera) + "."

    plural = "cuotas" in proximas
    if caida:
        texto += f" Con menos trabajo suele haber menos ingreso para {proximas}."
    elif vencida:
        texto += f" Con una cuota pendiente, {proximas} {'tienen' if plural else 'tiene'} más riesgo de atrasarse también."
    elif pagos[0].startswith("las cuotas se pagan con") and len(pagos) == 1:
        texto += f" Es un atraso leve, pero conviene seguir de cerca {proximas}."
    else:
        texto += f" Ese patrón anticipa riesgo de atraso en {proximas}."
    return texto + nota_gps
