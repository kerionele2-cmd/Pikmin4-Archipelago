# Referencia de Pikipedia

El archivo [pikipedia-index.jsonl](pikipedia-index.jsonl) registra las páginas del mapa del sitio publicado por [Pikipedia](https://www.pikminwiki.com/). Cada línea contiene el título, enlace y fecha de modificación disponible. Incluye páginas ajenas a Pikmin 4 y espacios de nombres como archivos y categorías.

El índice permite localizar fuentes. Los artículos conservan su contenido en la wiki. Al incorporar reglas al AP, consultar el artículo correspondiente y comprobar el requisito en el juego cuando sea posible.

## Actualización

Desde la raíz del proyecto, ejecutar

```powershell
py -3 tools/index_pikipedia.py
```

El script descarga únicamente los mapas del sitio publicados. No descarga artículos ni imágenes.

## Consultas útiles

Para encontrar páginas sobre tesoros

```powershell
Select-String -Path docs/pikipedia-index.jsonl -Pattern 'Pikmin 4 treasures'
```

Para localizar referencias sobre Dandori y expediciones

```powershell
Select-String -Path docs/pikipedia-index.jsonl -Pattern 'Dandori Challenge|Night expedition'
```
