# REQ-004 · Acceso por usuario, roles y trazabilidad (requerimiento de usuario)

**Código:** REQ-004 · **Requisito:** RF-10 · **Reglas:** RN-10 (y RN-08) · **Tarea:** T-19 · **Historia:** HU-004

## Objetivo
Que solo personas autorizadas vean contratos y que cada decisión quede a nombre de quien la tomó, con
una sola persona (el jefe de cobranzas) autorizada a cambiar las reglas.

## Descripción
Los asesores de cobranza inician sesión para ver contratos y aprobar acciones. Solo el supervisor o jefe
de cobranzas puede cambiar las reglas de negocio (días de mora, horizonte, porcentaje priorizado, catálogo
de acciones y recálculo). Cada decisión y cada cambio de reglas queda registrado con el nombre de quien
lo hizo. Pedido por Joseph el 29 nov, a raíz de un hallazgo del evaluador (cambios sin identidad).

## Actores
Asesor de cobranza (consulta y aprueba) · Jefe de cobranzas (además cambia reglas) · Administrador técnico (define los usuarios en `.env`).

## Precondiciones
La variable `USUARIOS` existe en `.env` con al menos un usuario. Sin ella nadie puede entrar (503, con aviso claro).

## Flujo funcional
1. La persona abre la app y ve la pantalla de ingreso.
2. Escribe usuario y clave. Si son correctos, la app crea una sesión de 8 horas y muestra su nombre y rol arriba.
3. El asesor ve «Contratos por atender» y el detalle, y puede aprobar o descartar acciones. En «Reglas de negocio» solo consulta.
4. El jefe además cambia reglas, activa o desactiva acciones y recalcula.
5. «Cerrar sesión» devuelve a la pantalla de ingreso.

## Reglas de negocio
RN-10 (docs/02-analisis.md). Relacionada: RN-08 (toda acción espera la aprobación del gestor).

## Validaciones
Formato de `USUARIOS`: `usuario:clave:rol:Nombre` separados por «;»; los roles válidos son `asesor` y `jefe`; las entradas mal escritas se ignoran. Sesión firmada: una cookie alterada, vencida o de un usuario retirado no sirve.

## Excepciones
- Sin sesión: toda ruta `/api/*` responde 401 y la página muestra el ingreso.
- Rol insuficiente: 403 con el mensaje «Solo el jefe de cobranzas puede cambiar las reglas de negocio»; no se cambia nada.
- Usuario o clave incorrectos: el mismo mensaje en ambos casos, sin pistas.
- 5 fallos seguidos (por usuario y dirección): bloqueo de 5 minutos (429), aunque la clave sea correcta.
- Sin `USUARIOS` configurada: 503 que explica que falta configurar.

## Requisitos no funcionales
Cookie `sesion` con `httponly`, `samesite=lax` y `secure` bajo https; comparación de claves en tiempo constante; escritura de archivos de estado atómica y con candado (un solo proceso del servidor); las claves nunca van al repositorio ni se muestran.

## Fuera de alcance
Inicio de sesión corporativo (SSO), cambio de clave desde la pantalla, varios procesos del servidor, recuperación de clave.

## Supuestos
**Supuesto:** dos roles bastan para el prototipo (asesor y jefe), a validar con Millennium. **Supuesto:** sesión de 8 horas (una jornada).

## Criterios generales de aceptación
CA-10 a CA-14 en `docs/historias/HU-004.md`; casos CP-10 a CP-17 en `docs/pruebas/casos-prueba.md`; pruebas en `tests/test_t19_acceso.py`; datos en `tests/datos/DP-010-acceso.json`.

## Actualización (30 nov, 7 p. m., pedido de Joseph)
El asesor **no ve** la pantalla de Reglas: el menú solo muestra «Reglas de negocio» al jefe, y si un asesor abre esa dirección ve «Esta pantalla es solo para el jefe de cobranzas». El servidor sigue sin dejarle cambiar reglas, catálogo ni recalcular (403). La lectura de reglas por la API se mantiene, porque la lista de contratos usa la fecha de corte y el porcentaje vigente.
