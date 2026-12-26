"use strict";

/*
 * MapFrame Identify — jQuery 3.7.1 / Flask API compatibility / draggable dialog
 * Server contract:
 * POST /uploadImg  multipart field "image" -> { states, msg, img_name: [filename], map_frames }
 * POST /transPoint JSON { groundPts, picPts, mapframes }
 *                 -> { mapframes_geojson }
 * Coordinates are [longitude, latitude] and [pixelX, pixelY].
 */
jQuery(($) => {
    const MIN_POINTS = 3;
    const MIN_ZOOM = 1;
    const MAX_ZOOM = 12;
    const API_TIMEOUT = 300000;
    const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));

    const ui = {
        file: $("#index_map"), fileName: $("#fileName"),
        statusTitle: $("#statusTitle"), statusText: $("#statusText"),
        status: $("#appStatus"), spinner: $("#statusSpinner"), error: $("#appError"),
        hint: $("#pickHint"), resultMode: $("#resultMode"), sizeWarning: $("#sizeWarning"),
        zoomIn: $("#zoomIn"), zoomOut: $("#zoomOut"), zoomReset: $("#zoomReset"),
        zoomLevel: $("#zoomLevel"), rows: $("#pointRows"), count: $("#pointCount"),
        pointStatus: $("#pointStatus"), progress: $("#pointProgress"), help: $("#pointHelp"),
        resetPoints: $("#resetPoints"), submit: $("#lnglatInputBtn"),
        map: $("#map1"), mapEmpty: $("#mapEmpty"),
        download: $(".downloadBtn"),
        dialog: $("#dialog"), form: $("#coordinateForm"), dialogTitle: $("#dialogTitle"),
        dialogPixel: $("#dialogPixel"), lng: $("#lng"), lat: $("#lat"),
        dialogError: $("#dialogError"), markers: $("#pointLayer")
    };

    const panels = [
        { viewport: $("#originalViewport"), stage: $("#originalStage"), img: $("#previewImg"),
          empty: $("#originalEmpty"), size: $("#originalSize"), ready: false },
        { viewport: $("#resultViewport"), stage: $("#resultStage"), img: $("#resultImg"),
          empty: $("#resultEmpty"), size: $("#resultSize"), ready: false }
    ];

    const state = {
        phase: "upload",
        busy: false,
        mapframes: null,
        geojson: null,
        points: [],
        draft: null,
        zoom: 1,
        center: { x: .5, y: .5 },
        map: null
    };

    function showError(message = "") {
        ui.error.text(message);
        ui.error.prop("hidden", !message);
    }

    function setPhase(phase, title, detail, busy = false) {
        state.phase = phase;
        state.busy = busy;
        ui.statusTitle.text(title);
        ui.statusText.text(detail);
        ui.spinner.prop("hidden", !busy);
        ui.status.toggleClass("is-success", phase === "done");
        ui.file.prop("disabled", busy);

        const current = { upload: 0, recognize: 1, points: 2, transform: 3, done: 3 }[phase];
        $(".steps li").each((i, li) => {
            const $li = $(li);
            $li.toggleClass("is-complete", i < current || phase === "done");
            if (i === current) $li.attr("aria-current", "step");
            else $li.removeAttr("aria-current");
        });

        updateControls();
    }

    function canPick() {
        return panels[1].ready && state.mapframes !== null && !state.busy;
    }

    function updateControls() {
        const ready = canPick();
        ui.hint.prop("hidden", !ready);
        ui.resultMode.text(ready ? "可點選控制點" :
            state.phase === "recognize" ? "辨識中" :
            state.phase === "transform" ? "轉換中" : "等待辨識");
        panels[1].viewport.toggleClass("can-pick", ready);
        const anyImage = panels.some(p => p.ready);
        ui.zoomIn.prop("disabled", !anyImage || state.zoom >= MAX_ZOOM);
        ui.zoomOut.prop("disabled", !anyImage || state.zoom <= MIN_ZOOM);
        ui.zoomReset.prop("disabled", !anyImage);
        ui.zoomLevel.text(Math.round(state.zoom * 100) + "%");
        ui.submit.prop("disabled", !ready || state.points.length < MIN_POINTS);
        ui.resetPoints.prop("disabled", !ready || state.points.length === 0);
        ui.rows.find("button").prop("disabled", !ready);
        ui.download.prop("hidden", !state.geojson);
        ui.download.prop("disabled", state.busy);
    }

    // Coordinates are normalized for the shared viewport, but each marker
    // stores integer original-image pixels. No pageX/pageY offsets are stored.
    function panelGeometry(panel) {
        const vw = panel.viewport[0].clientWidth;
        const vh = panel.viewport[0].clientHeight;
        if (!panel.ready || !vw || !vh) return null;
        const nw = panel.img[0].naturalWidth, nh = panel.img[0].naturalHeight;
        if (!nw || !nh) return null;
        const fit = Math.min(vw / nw, vh / nh);
        const width = nw * fit * state.zoom;
        const height = nh * fit * state.zoom;
        const offset = (viewportSize, imageSize, center) =>
            imageSize <= viewportSize ? (viewportSize - imageSize) / 2 :
                clamp(viewportSize / 2 - center * imageSize, viewportSize - imageSize, 0);
        return { width, height, vw, vh,
            left: offset(vw, width, state.center.x),
            top: offset(vh, height, state.center.y) };
    }

    function renderView() {
        for (const panel of panels) {
            const g = panelGeometry(panel);
            if (!g) continue;
            panel.stage.css({
                width: g.width + "px",
                height: g.height + "px",
                transform: `translate(${g.left}px, ${g.top}px)`
            });
        }
        updateControls();
    }

    function setCenterFromOffset(g, left, top) {
        state.center.x = g.width > g.vw
            ? (g.vw / 2 - clamp(left, g.vw - g.width, 0)) / g.width : .5;
        state.center.y = g.height > g.vh
            ? (g.vh / 2 - clamp(top, g.vh - g.height, 0)) / g.height : .5;
    }

    // Zoom about the pointer on whichever panel receives the wheel event.
    // Both images share the same relative zoom and normalized viewing center.
    function zoomAt(panel, newZoom, x, y) {
        const before = panel ? panelGeometry(panel) : null;
        const oldZoom = state.zoom;
        state.zoom = clamp(newZoom, MIN_ZOOM, MAX_ZOOM);
        if (before && oldZoom !== state.zoom) {
            const u = clamp((x - before.left) / before.width, 0, 1);
            const v = clamp((y - before.top) / before.height, 0, 1);
            const after = panelGeometry(panel);
            setCenterFromOffset(after, x - u * after.width, y - v * after.height);
        }
        if (state.zoom === 1) state.center = { x: .5, y: .5 };
        renderView();
    }

    function resetView() {
        state.zoom = 1;
        state.center = { x: .5, y: .5 };
        renderView();
    }

    function zoomFromButton(factor) {
        const panel = panels[1].ready ? panels[1] : panels[0];
        if (!panel.ready) return;
        zoomAt(panel, state.zoom * factor, panel.viewport[0].clientWidth / 2, panel.viewport[0].clientHeight / 2);
    }

    ui.zoomIn.on("click", () => zoomFromButton(1.25));
    ui.zoomOut.on("click", () => zoomFromButton(1 / 1.25));
    ui.zoomReset.on("click", resetView);

    for (const panel of panels) {
        const $viewport = panel.viewport;
        const viewport = $viewport[0];
        let drag = null;

        viewport.addEventListener("wheel", (event) => {
            if (!panel.ready) return;
            event.preventDefault();
            const rect = viewport.getBoundingClientRect();
            const delta = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? rect.height : 1);
            zoomAt(panel, state.zoom * Math.exp(clamp(-delta * .0018, -.6, .6)),
                event.clientX - rect.left, event.clientY - rect.top);
        }, { passive: false });

        $viewport.on("pointerdown", (e) => {
            const event = e.originalEvent ?? e;
            if (!panel.ready || drag || !event.isPrimary || event.button !== 0) return;
            const g = panelGeometry(panel);
            if (!g) return;
            drag = { id: event.pointerId, x: event.clientX, y: event.clientY,
                     left: g.left, top: g.top, moved: false };
            viewport.setPointerCapture(event.pointerId);
        });

        $viewport.on("pointermove", (e) => {
            const event = e.originalEvent ?? e;
            if (!drag || event.pointerId !== drag.id) return;
            const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
            if (!drag.moved && Math.hypot(dx, dy) < 5) return;
            drag.moved = true;
            $viewport.addClass("is-dragging");
            const g = panelGeometry(panel);
            if (g) {
                setCenterFromOffset(g, drag.left + dx, drag.top + dy);
                renderView();
            }
        });

        function stopDrag(event, canceled = false) {
            if (!drag || event.pointerId !== drag.id) return;
            const moved = drag.moved || Math.hypot(event.clientX - drag.x, event.clientY - drag.y) >= 5;
            drag = null;
            $viewport.removeClass("is-dragging");
            if (viewport.hasPointerCapture(event.pointerId)) viewport.releasePointerCapture(event.pointerId);
            // A pan must never create a control point.
            if (canceled || moved || panel !== panels[1] || !canPick() || ui.dialog.prop("open")) return;
            const rect = panel.img[0].getBoundingClientRect();
            if (!rect.width || !rect.height) return;
            const x = (event.clientX - rect.left) / rect.width;
            const y = (event.clientY - rect.top) / rect.height;
            if (x < 0 || x >= 1 || y < 0 || y >= 1) return; // letterbox, not image
            openPointDialog({
                x: clamp(Math.round(x * panel.img[0].naturalWidth), 0, panel.img[0].naturalWidth - 1),
                y: clamp(Math.round(y * panel.img[0].naturalHeight), 0, panel.img[0].naturalHeight - 1)
            });
        }

        $viewport.on("pointerup", e => stopDrag(e.originalEvent ?? e));
        $viewport.on("pointercancel", e => stopDrag(e.originalEvent ?? e, true));
        $viewport.on("lostpointercapture", () => {
            drag = null;
            $viewport.removeClass("is-dragging");
        });
        $viewport.on("dragstart", event => event.preventDefault());
    }

    // Recompute fit on responsive resize. Markers are children of the image
    // stage and keep their relative position without recalculating pixel data.
    if ("ResizeObserver" in window) {
        const observer = new ResizeObserver(renderView);
        panels.forEach(panel => observer.observe(panel.viewport[0]));
    } else {
        $(window).on("resize", renderView);
    }

    function clearPanel(panel) {
        panel.ready = false;
        panel.img.removeAttr("src");
        panel.stage.prop("hidden", true);
        panel.empty.prop("hidden", false);
        panel.size.text("—");
        panel.viewport.removeClass("has-image can-pick");
    }

    function loadImage(panel, url) {
        return new Promise((resolve, reject) => {
            const timer = setTimeout(() => {
                cleanup();
                panel.img.removeAttr("src");
                reject(new Error("影像讀取逾時，請重新上傳。"));
            }, 60000);
            const cleanup = () => {
                clearTimeout(timer);
                panel.img.off(".mapframeImage");
            };
            const loaded = () => {
                cleanup();
                if (!panel.img[0].naturalWidth || !panel.img[0].naturalHeight) {
                    reject(new Error("影像沒有有效尺寸。"));
                    return;
                }
                panel.ready = true;
                panel.stage.prop("hidden", false);
                panel.empty.prop("hidden", true);
                panel.size.text(`${panel.img[0].naturalWidth} × ${panel.img[0].naturalHeight} px`);
                panel.viewport.addClass("has-image");
                renderView();
                resolve();
            };
            const failed = () => { cleanup(); reject(new Error("影像讀取失敗，請確認檔案格式或輸出路徑。")); };
            panel.img.one("load.mapframeImage", loaded);
            panel.img.one("error.mapframeImage", failed);
            panel.img.attr("src", url);
        });
    }

    function formatNumber(value) {
        // Keep precision in payload; the table displays up to 10 decimals.
        return Number(value.toFixed(10)).toString();
    }

    function renderPoints() {
        ui.markers.empty();
        ui.rows.empty();
        const panel = panels[1];
        const img = panel.img[0];

        state.points.forEach((point, index) => {
            const label = "P" + (index + 1);
            if (panel.ready) {
                $("<span>")
                    .addClass("picPoint")
                    .attr("data-label", label)
                    .css({
                        left: (point.x / img.naturalWidth * 100) + "%",
                        top: (point.y / img.naturalHeight * 100) + "%"
                    })
                    .appendTo(ui.markers);
            }

            const $row = $("<tr>");
            [label, point.x, point.y, formatNumber(point.lng), formatNumber(point.lat)].forEach((value, i) => {
                $("<td>").text(value).toggleClass("point-id", i === 0).appendTo($row);
            });

            const $actions = $("<div>").addClass("row-actions");
            [
                { label: "編輯", action: "edit" },
                { label: "刪除", action: "delete" }
            ].forEach(item => {
                $("<button>", { type: "button" })
                    .text(item.label)
                    .attr({
                        "data-action": item.action,
                        "data-index": String(index),
                        "aria-label": item.label + " " + label
                    })
                    .toggleClass("delete", item.action === "delete")
                    .appendTo($actions);
            });
            $("<td>").append($actions).appendTo($row);
            $row.appendTo(ui.rows);
        });

        if (!state.points.length) {
            $("<tr>").append(
                $("<td>", { colspan: 6 }).addClass("table-empty").text("尚未新增控制點")
            ).appendTo(ui.rows);
        }

        const count = state.points.length;
        const enough = count >= MIN_POINTS;
        ui.count.text(count + " / " + MIN_POINTS + " 組");
        ui.progress.prop("value", Math.min(count, MIN_POINTS));
        ui.pointStatus.text(enough ? "已達最低數量要求" : `尚需 ${MIN_POINTS - count} 組控制點`);
        ui.help.text(enough ? "可以繼續新增控制點，或執行座標轉換。" : "至少新增 3 組控制點後才能送出。");
        updateControls();
    }

    // Draggable coordinate dialog: use a fixed viewport position, not
    // page coordinates, so dragging never changes a control point's pixels.
    const $dialogHeader = ui.dialog.find(".dialog-header");
    $dialogHeader.attr("title", "拖曳標題列移動視窗");
    const DIALOG_MARGIN = 12;
    let dialogPosition = null;
    let dialogDrag = null;

    function dialogBounds() {
        const rect = ui.dialog[0].getBoundingClientRect();
        const vw = document.documentElement.clientWidth || window.innerWidth;
        const vh = document.documentElement.clientHeight || window.innerHeight;
        return { rect, vw, vh };
    }

    function placeDialog(left, top) {
        if (!ui.dialog.prop("open")) return;
        const { rect, vw, vh } = dialogBounds();
        const maxLeft = Math.max(DIALOG_MARGIN, vw - rect.width - DIALOG_MARGIN);
        const maxTop = Math.max(DIALOG_MARGIN, vh - rect.height - DIALOG_MARGIN);
        dialogPosition = {
            left: clamp(left, DIALOG_MARGIN, maxLeft),
            top: clamp(top, DIALOG_MARGIN, maxTop)
        };
        ui.dialog.css({
            left: dialogPosition.left + "px",
            top: dialogPosition.top + "px"
        });
    }

    function restoreDialogPosition() {
        if (!ui.dialog.prop("open")) return;
        const { rect, vw, vh } = dialogBounds();
        const position = dialogPosition ?? {
            left: (vw - rect.width) / 2,
            top: (vh - rect.height) / 2
        };
        placeDialog(position.left, position.top);
    }

    function stopDialogDrag(event) {
        if (!dialogDrag || (event && event.pointerId !== dialogDrag.id)) return;
        const pointerId = dialogDrag.id;
        dialogDrag = null;
        ui.dialog.removeClass("is-dialog-dragging");
        const header = $dialogHeader[0];
        if (header.hasPointerCapture(pointerId)) header.releasePointerCapture(pointerId);
    }

    $dialogHeader.on("pointerdown", function (e) {
        const event = e.originalEvent ?? e;
        // Leave the close button and other interactive controls untouched.
        if (!ui.dialog.prop("open") || dialogDrag ||
            event.isPrimary === false || event.button !== 0 ||
            $(event.target).closest("button, input, select, textarea, a").length) return;
        const rect = ui.dialog[0].getBoundingClientRect();
        dialogDrag = {
            id: event.pointerId,
            x: event.clientX,
            y: event.clientY,
            left: rect.left,
            top: rect.top
        };
        this.setPointerCapture(event.pointerId);
        ui.dialog.addClass("is-dialog-dragging");
        e.preventDefault();
    });

    $dialogHeader.on("pointermove", e => {
        const event = e.originalEvent ?? e;
        if (!dialogDrag || event.pointerId !== dialogDrag.id) return;
        placeDialog(
            dialogDrag.left + event.clientX - dialogDrag.x,
            dialogDrag.top + event.clientY - dialogDrag.y
        );
    });

    $dialogHeader.on("pointerup pointercancel lostpointercapture", e => {
        stopDialogDrag(e.originalEvent ?? e);
    });

    // Re-clamp the last position if the viewport changes or an error
    // message makes the dialog taller.
    $(window).on("resize", restoreDialogPosition);
    if ("ResizeObserver" in window) {
        const dialogObserver = new ResizeObserver(restoreDialogPosition);
        dialogObserver.observe(ui.dialog[0]);
    }

    function openPointDialog(pixel, index = null) {
        if (!canPick() || ui.dialog.prop("open")) return;
        state.draft = { x: pixel.x, y: pixel.y, index };
        const existing = index === null ? null : state.points[index];
        ui.dialogTitle.text(existing ? "編輯地理控制點" : "新增地理控制點");
        ui.dialogPixel.text(`P${(index === null ? state.points.length : index) + 1} · 像素 X: ${pixel.x} / Y: ${pixel.y}`);
        ui.lng.val(existing ? String(existing.lng) : "");
        ui.lat.val(existing ? String(existing.lat) : "");
        clearDialogError();
        ui.dialog[0].showModal();
        restoreDialogPosition();
        ui.lng.trigger("focus");
    }

    function clearDialogError() {
        ui.dialogError.prop("hidden", true);
        ui.dialogError.text("");
        ui.lng.removeAttr("aria-invalid");
        ui.lat.removeAttr("aria-invalid");
    }

    function readCoordinate(input, min, max, label) {
        const raw = String(input.val() ?? "").trim();
        // Reject blank values, partial numbers, hex, Infinity and NaN.
        const validDecimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(raw);
        const number = Number(raw);
        if (!validDecimal || !Number.isFinite(number) || number < min || number > max) {
            input.attr("aria-invalid", "true");
            throw new Error(`${label}須為 ${min} 至 ${max} 的有效十進位數值。`);
        }
        return number;
    }

    ui.form.on("submit", (event) => {
        event.preventDefault();
        if (!state.draft || !canPick()) return;
        clearDialogError();
        let lng, lat;
        try {
            lng = readCoordinate(ui.lng, -180, 180, "經度");
            lat = readCoordinate(ui.lat, -90, 90, "緯度");
        } catch (error) {
            ui.dialogError.text(error.message);
            ui.dialogError.prop("hidden", false);
            restoreDialogPosition();
            ui.form.find('[aria-invalid="true"]').first().trigger("focus");
            return;
        }

        const point = { x: state.draft.x, y: state.draft.y, lng, lat };
        if (state.draft.index === null) state.points.push(point);
        else state.points[state.draft.index] = point;
        ui.dialog[0].close();
        onPointsChanged();
    });

    $("#dialogClose").on("click", () => ui.dialog[0].close());
    $("#dialogCancel").on("click", () => ui.dialog[0].close());
    ui.dialog.on("close", () => {
        stopDialogDrag();
        state.draft = null;
        clearDialogError();
    });

    ui.rows.on("click", "button[data-action]", function () {
        if (!canPick()) return;
        const $button = $(this);
        const index = Number($button.attr("data-index"));
        const point = state.points[index];
        if (!point) return;
        if ($button.attr("data-action") === "edit") openPointDialog(point, index);
        else if ($button.attr("data-action") === "delete") {
            state.points.splice(index, 1);
            onPointsChanged();
        }
    });

    ui.resetPoints.on("click", () => {
        if (!canPick() || !state.points.length) return;
        if (!window.confirm("確定要清除全部控制點嗎？")) return;
        state.points = [];
        onPointsChanged();
    });

    function invalidateMap() {
        state.geojson = null;
        if (state.map) {
            state.map.setTarget(undefined);
            state.map.dispose();
            state.map = null;
        }
        ui.map.empty();
        ui.map.prop("hidden", true);
        ui.mapEmpty.prop("hidden", false);
        ui.mapEmpty.find("p").text("完成座標轉換後顯示地圖");
        ui.download.prop("hidden", true);
    }

    function onPointsChanged() {
        // Never let users download results based on obsolete control points.
        invalidateMap();
        showError();
        const n = state.points.length;
        setPhase("points", n >= MIN_POINTS ? "控制點已達最低數量" : "請點選控制點",
            n >= MIN_POINTS ? "可繼續新增控制點，或送出資料進行座標轉換。" :
                `請在辨識結果影像上點選已知位置，尚需 ${MIN_POINTS - n} 組控制點。`);
        renderPoints();
    }

    // Flask can return HTTP 200 even when the operation failed.
    function apiMessage(data, fallback = "") {
        for (const key of ["msg", "error", "message"]) {
            if (typeof data?.[key] === "string" && data[key].trim()) {
                return data[key];
            }
        }
        return fallback;
    }

    function requestJSON(url, data, contentType) {
        return new Promise((resolve, reject) => {
            $.ajax({
                url,
                method: "POST",
                data,
                processData: false,
                contentType,
                dataType: "json",
                timeout: API_TIMEOUT
            }).done(response => {
                if (response?.states === "error") {
                    reject(new Error(apiMessage(response, "伺服器處理失敗。")));
                    return;
                }
                resolve(response);
            }).fail((xhr, textStatus) => {
                if (textStatus === "timeout") {
                    reject(new Error("伺服器處理逾時，請稍後再試。"));
                    return;
                }
                if (!xhr.status) {
                    reject(new Error("無法連線至伺服器，請確認服務是否啟動。"));
                    return;
                }
                if (textStatus === "parsererror") {
                    reject(new Error(`伺服器回傳非 JSON 資料（HTTP ${xhr.status}）。`));
                    return;
                }
                const detail = apiMessage(xhr.responseJSON);
                reject(new Error(`HTTP ${xhr.status}${detail ? "：" + detail.slice(0, 300) : ""}`));
            });
        });
    }

    function parseUploadResponse(data) {
        if (!data || typeof data !== "object") {
            throw new Error("辨識 API 回傳格式異常。");
        }
        // app.py returns the filename in a one-element list, because this
        // front end uploads a single image at a time.
        const imageName = Array.isArray(data.img_name)
            ? (data.img_name.length === 1 ? data.img_name[0] : null)
            : data.img_name;
        if (typeof imageName !== "string" || !imageName.trim()) {
            throw new Error("辨識 API 未回傳有效的單一圖片檔名（img_name）。");
        }
        if (data.map_frames == null) {
            throw new Error("辨識 API 未回傳圖框座標（map_frames）。");
        }
        // Preserve the original map_frames format for /transPoint.
        return {
            imageUrl: "/output/" + encodeURIComponent(imageName),
            mapframes: data.map_frames
        };
    }

    ui.file.on("change", async () => {
        const file = ui.file[0].files?.[0];
        if (!file || state.busy) return;
        // Allow selecting the same image again after an error.
        ui.file.val("");
        ui.fileName.text(file.name);
        ui.fileName.attr("title", file.name);
        showError();
        invalidateMap();
        state.mapframes = null;
        state.points = [];
        if (ui.dialog.prop("open")) ui.dialog[0].close();
        panels.forEach(clearPanel);
        ui.sizeWarning.prop("hidden", true);
        setPhase("recognize", "圖框辨識中", "正在上傳並辨識地圖，請稍候。", true);
        renderPoints();
        resetView();

        try {
            const localUrl = URL.createObjectURL(file);
            try { await loadImage(panels[0], localUrl); }
            finally { URL.revokeObjectURL(localUrl); }

            const body = new FormData();
            body.append("image", file);
            const data = await requestJSON("/uploadImg", body, false);
            const { imageUrl, mapframes } = parseUploadResponse(data);
            await loadImage(panels[1], imageUrl);
            state.mapframes = mapframes;
            ui.sizeWarning.prop("hidden",
                panels[0].img[0].naturalWidth === panels[1].img[0].naturalWidth &&
                panels[0].img[0].naturalHeight === panels[1].img[0].naturalHeight);
            setPhase("points", "圖框辨識完成，請點選控制點",
                "辨識結果已可點選。至少需要 3 組已知經緯度的位置。");
        } catch (error) {
            state.mapframes = null;
            clearPanel(panels[1]);
            setPhase("upload", "辨識未完成", "請重新選擇影像後再試。");
            showError("圖片辨識失敗：" + error.message);
        }
        resetView();
        renderPoints();
    });

    // The original application uses a Google XYZ basemap and displays
    // index_num labels. Keep that basemap and the GeoJSON field names.
    function showMap(geojson) {
        if (!window.ol) throw new Error("OpenLayers 尚未載入。");
        const features = new ol.format.GeoJSON().readFeatures(geojson, {
            dataProjection: "EPSG:4326",
            featureProjection: "EPSG:3857"
        });
        const source = new ol.source.Vector({ features });
        const styles = new Map();
        const layer = new ol.layer.Vector({
            source,
            style: feature => {
                const label = String(feature.get("index_num") ?? "");
                if (!styles.has(label)) {
                    styles.set(label, new ol.style.Style({
                        stroke: new ol.style.Stroke({ color: "#146bba", width: 1.5 }),
                        fill: new ol.style.Fill({ color: "rgba(30,144,255,0.22)" }),
                        text: new ol.style.Text({
                            font: '14px system-ui, sans-serif',
                            text: label, placement: "point",
                            fill: new ol.style.Fill({ color: "#173044" }),
                            stroke: new ol.style.Stroke({ color: "#fff", width: 3 })
                        })
                    }));
                }
                return styles.get(label);
            }
        });

        ui.mapEmpty.prop("hidden", true);
        ui.map.prop("hidden", false);
        state.map = new ol.Map({
            target: ui.map[0],
            layers: [
                new ol.layer.Tile({ source: new ol.source.XYZ({
                    crossOrigin: "anonymous",
                    url: "https://mt{0-3}.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}"
                }) }),
                layer
            ],
            view: new ol.View({
                center: ol.proj.fromLonLat([120.5, 23.62]),
                zoom: 7
            }),
            interactions: ol.interaction.defaults.defaults({ doubleClickZoom: false })
        });

        // Fit only after the previously hidden container becomes visible.
        state.map.updateSize();
        const extent = source.getExtent();
        if (features.length && extent.every(Number.isFinite) &&
            extent[0] <= extent[2] && extent[1] <= extent[3]) {
            state.map.getView().fit(extent, {
                padding: [48, 48, 48, 48],
                maxZoom: 17,
                duration: 0
            });
        }
        return features.length;
    }

    ui.submit.on("click", async () => {
        if (!canPick() || state.points.length < MIN_POINTS) return;
        showError();
        invalidateMap();
        setPhase("transform", "座標轉換中", "正在計算地理座標並建立 GeoJSON，請稍候。", true);
        const payload = {
            groundPts: state.points.map(p => [p.lng, p.lat]),
            picPts: state.points.map(p => [p.x, p.y]),
            mapframes: state.mapframes
        };
        try {
            const data = await requestJSON("/transPoint", JSON.stringify(payload), "application/json; charset=UTF-8");
            let geojson = data?.mapframes_geojson;
            if (typeof geojson === "string") geojson = JSON.parse(geojson);
            if (geojson?.type !== "FeatureCollection" || !Array.isArray(geojson.features)) {
                throw new Error("轉換 API 未回傳有效的 GeoJSON FeatureCollection。");
            }

            // A map library or basemap error must not discard the actual API output.
            state.geojson = geojson;
            let count;
            try {
                count = showMap(geojson);
            } catch (mapError) {
                if (state.map) {
                    state.map.setTarget(undefined);
                    state.map.dispose();
                    state.map = null;
                }
                ui.map.empty();
                ui.map.prop("hidden", true);
                ui.mapEmpty.prop("hidden", false);
                ui.mapEmpty.find("p").text("地圖顯示失敗，但可下載 GeoJSON。");
                showError("地圖顯示失敗：" + mapError.message);
            }
            setPhase("done", "座標轉換完成",
                count === undefined ? "GeoJSON 已產生，可下載；地圖顯示未完成。" :
                count === 0 ? "回傳的 GeoJSON 沒有圖幅，可下載空的 FeatureCollection。" :
                `已取得 ${count} 個圖幅，可檢查地圖並下載 GeoJSON。`);
        } catch (error) {
            invalidateMap();
            setPhase("points", "座標轉換失敗", "已保留控制點，可確認資料後重試。");
            showError("座標轉換失敗：" + error.message);
        }
        renderPoints();
    });

    ui.download.on("click", () => {
        if (!state.geojson || state.busy) return;
        const blob = new Blob([JSON.stringify(state.geojson)], { type: "application/geo+json" });
        const url = URL.createObjectURL(blob);
        const $link = $("<a>", { href: url, download: "export.geojson" }).appendTo("body");
        $link[0].click();
        $link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    });

    renderPoints();
    renderView();
});
