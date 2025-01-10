$(() => {
    // 地圖
    var protocol = (window.location.protocol == 'https:' ? 'https:' : 'http:');
    const extent = [0, 0, 9035, 7239];
    const projection = new ol.proj.Projection({
        extent: extent,
    });
    var xsource1 = new ol.source.XYZ();
    var msource0 = new ol.source.Vector();
    var mlayer0 = new ol.layer.Vector({ source: msource0 });
    var msource1 = new ol.source.Vector();
    var mlayer1 = new ol.layer.Vector({ source: msource1 });

    // // 圖片操作
    // const picControl = () => {
    //     var percent = 50;
    //     $('#previewImg').bind('mousewheel', (e) => {
    //         console.log(e);
    //         if (e.originalEvent.wheelDelta / 120 > 0) {
    //             percent += 10;
    //         };
    //         var percentStr = percent + '%'
    //         $('#previewImg').width(percentStr);
    //     })
    // }
    // 圖片在前面顯示
    const readUrl = (input) => {
        if ($('.picPoint')) {
            $('.picPoint').remove()
        }
        $('.downloadBtn').hide();
        $('#map1').hide();
        let reader = new FileReader();
        reader.onload = (e) => {
            // console.log(e.target.result);
            if ($('#previewImg')) {
                $('#previewImg').remove();
                $('#inputImg').append($('<img id="previewImg" style="width:800px;"/>').attr('src', e.target.result));
            } else {
                $('#inputImg').append($('<img id="previewImg" style="width:800px;"/>').attr('src', e.target.result));
            }
        }
        reader.readAsDataURL(input.files[0]);
        console.log(input.files[0].name);
    }
    // 加入點位資訊
    // let markers = [[], []];
    // const addMark = (mapIdx, coord) => {
    //     console.log(coord);
    //     let d = markers[(mapIdx + 1) % 2].length - markers[mapIdx].length;
    //     if (d == 0 || d == 1) {
    //         var marker = new ol.Feature(new ol.geom.Point(coord));
    //         markers[mapIdx].push(coord);
    //         if (mapIdx == 0)
    //             msource0.addFeature(marker);
    //         else {
    //             msource1.addFeature(marker);
    //         }
    //     }
    // }

    // 彈出視窗介面
    $("#dialog").dialog({
        autoOpen: false,
        width: 250,
        buttons: {
            "送出": () => {
                let picXY = $("#dialog").data('picXY');
                let picPointLocation = $("#dialog").data('picPointLocation');
                // let lnglat = $("#dialog").data('lnglat');
                let lnglat = $("#dialog").data('lnglat');
                picPointLocation.push(picXY);
                // console.log(picPointLocation);
                let lng = parseFloat($('#lng').val());
                let lat = parseFloat($('#lat').val());
                lnglat.push([lng, lat])
                // console.log(lnglat);
                $('#lng').val('');
                $('#lat').val('');
                callback(lnglat, picPointLocation);
                $("#dialog").dialog("close");
            },
            "取消": () => {
                let count = $("#dialog").data('count');
                $('#lng').val('');
                $('#lat').val('');
                $(`#${count}`).remove();
                let lnglat = $("#dialog").data('lnglat');
                let picPointLocation = $("#dialog").data('picPointLocation');
                callback(lnglat, picPointLocation);
                $("#dialog").dialog("close");
            }
        }
    });
    // 資料傳後端
    let mapframes;
    const get_data = () => {
        let mapUrl, imgUrl;
        $('#index_map').on('change', async (e) => {
            readUrl(e.target);
            // 新增 formData，用formData把圖片塞進後端
            // let data = { 'image': e.target.files[0] }
            let data = new FormData();
            data.append('image', e.target.files[0]);
            // 傳送資料
            $('#transResult').html('<h4>外框辨識中請稍後...</h4>')
            const transImg = () => {
                return new Promise((resolve, reject) => {
                    axios.post('/uploadImg', data, {
                        headers: {
                            'Content-Type': 'multipart/form-data',
                        },
                    }).then((response) => {
                        // 重置辨識區
                        $('#transResult').empty();
                        mapframes = response.data.map_frames;
                        mapUrl = '/uploads/' + e.target.files[0].name;
                        console.log(response.data)
                        // 輸出辨識結果
                        imgUrl = '/output/' + response.data.img_name;
                        if ($('#resultImg')) {
                            $('#resultImg').remove();
                            $('#transResult').append($('<img id="resultImg"/>').attr('src', imgUrl));
                        } else {
                            $('#transResult').append('<h4>點選地圖加入控制點</h4>');
                            $('#transResult').append($('<img id="resultImg">').attr('src', imgUrl));
                        }
                        resolve();
                    });
                })
            }
            await transImg();
            var xlayer = new ol.layer.Image({
                source: new ol.source.ImageStatic({
                    'crossOrigin': 'anonymous',
                    'url': mapUrl,
                    'projection': projection,
                    'imageExtent': extent,
                    'imageLoadFunction': function (image, src) {
                        var request = new XMLHttpRequest();
                        request.open('GET', src, true);
                        request.responseType = 'arraybuffer';
                        request.onload = function () {
                            var arr = new Uint8Array(request.response);
                            var raw = arr.reduce((acc, i) => acc += String.fromCharCode.apply(null, [i]), '');
                            var b64 = btoa(raw);
                            var dataType = 'jpg';
                            imageURI = 'data:image/' + dataType + ';base64,' + b64;
                            image.getImage().src = imageURI;
                        };
                        request.send();
                    }
                }),
            });
            // 顯示地圖
            // $('.map').show();
            // 圖片操作
            // map2.on('click', (e) => {
            //     console.log(e.coordinate);
            //     // addMark(1, e.coordinate);
            // });
            // 地圖操作
            // map1.on('click', (e) => {
            //     console.log(e.coordinate);
            //     // console.log(mapUrl);
            //     // addMark(0, [e.coordinate[0], e.coordinate[1]]);
            // });
            // 轉換後indexmap操作
            let lnglat = [];
            let picPointLocation = [];
            let count = 0;
            $('#resultImg').on('click', (e) => {
                let size = 5;
                // console.log($('#resultImg').width(), $('#resultImg').height());
                let naturalW = $('#resultImg')[0].naturalWidth;
                let naturalH = $('#resultImg')[0].naturalHeight;
                let picW = $('#resultImg').width();
                let picH = $('#resultImg').height();
                let pageX = e.pageX - $('#resultImg').offset().left;
                let pageY = e.pageY - $('#resultImg').offset().top;
                let picX = Math.round(pageX) * (naturalW / picW);
                let picY = Math.round(pageY) * (naturalH / picH);
                let picXY = [Math.round(picX, 0), Math.round(picY, 0)]
                // console.log(e.pageY);
                // $('#transResult').append(`<div style="width: ${size}px; height: ${size}px; background: black; top: ${picH + size}px; left: ${picW + size}px; border-radius: ${size}px"></div>`);
                $('body').append(`<div id="${count}" class="picPoint" style="width: ${size}px; height: ${size}px; top: ${e.pageY - size / 2}px; left: ${e.pageX - size / 2}px; border-radius: ${size}px"></div>`);
                // $(this).parent()
                // 彈出視窗輸入經緯度
                $("#dialog").data('picXY', picXY);
                $("#dialog").data('count', count);
                $("#dialog").data('picPointLocation', picPointLocation);
                $("#dialog").data('lnglat', lnglat);
                $("#dialog").dialog("open");
                count += 1;
                callback = (lnglat, picPointLocation) => {
                    $('#lnglatInput').remove();
                    let lnglatStr = '';
                    lnglat.forEach(e => {
                        lnglatStr = lnglatStr + `[${e}] `;
                    });
                    if (lnglat.length < 3) {
                        let needPoint = 3 - lnglat.length;
                        $('#transResult').append(`<h5 id='lnglatInput'>您輸入的經緯度坐標為：${lnglatStr}，尚須輸入${needPoint}組控制點</h5>`);
                    } else {
                        $('#transResult').append(`
                        <h5 id='lnglatInput'>
                            您輸入的經緯度坐標為：${lnglatStr}
                            <button id="lnglatInputBtn">送出</button>
                        </h5>
                        `);
                    }
                    $('#lnglatInputBtn').on('click', async (e) => {
                        console.log(lnglat);
                        console.log(picPointLocation);
                        let transdata = {
                            'groundPts': lnglat,
                            'picPts': picPointLocation,
                            'mapframes': mapframes
                        }
                        // console.log(transdata);
                        let framesGeoJson;
                        const transPoint = () => {
                            return new Promise((resolve, reject) => {
                                axios.post('/transPoint', transdata, {
                                    headers: {
                                        'Content-Type': 'application/json'
                                    }
                                }).then((response) => {
                                    framesGeoJson = response.data.mapframes_geojson
                                    resolve();
                                });
                            });
                        };
                        await transPoint();
                        var map1 = new ol.Map({
                            layers: [
                                new ol.layer.Tile({ //1: Google
                                    source: new ol.source.XYZ({
                                        crossOrigin: 'anonymous',
                                        url: protocol + '//mt{0-3}.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}',
                                    })
                                }),
                                new ol.layer.Tile({
                                    source: new ol.source.TileDebug(),
                                }),
                                // new ol.layer.Tile({ source: xsource1 }),
                                mlayer1,
                            ],
                            target: 'map1',
                            view: new ol.View({
                                //center: ol.proj.transform([120.973882,23.57565],'EPSG:4326','EPSG:3857'),
                                center: ol.proj.fromLonLat([120.5, 23.62]),
                                zoom: 7,
                            }),
                            logo: false,
                            interactions: ol.interaction.defaults.defaults({
                                doubleClickZoom: false,
                            }),
                        });
                        $('.map').show();
                        $('.downloadBtn').show();
                        console.log(framesGeoJson);
                        const frameStyle = {
                            'Polygon': new ol.style.Style({
                                stroke: new ol.style.Stroke({
                                    color: 'blue',
                                    lineDash: [4],
                                    width: 3,
                                }),
                                fill: new ol.style.Fill({
                                    color: 'rgba(0, 0, 255, 0.1)',
                                }),
                            }),
                        };
                        var frameSource = new ol.source.Vector({
                            features: new ol.format.GeoJSON().readFeatures(framesGeoJson,
                                { featureProjection: 'EPSG:3857' }
                            )
                        });
                        styleFunction = (feature) => {
                            return [
                                new ol.style.Style({
                                    stroke: new ol.style.Stroke({
                                        color: 'blue',
                                        width: 1,
                                    }),
                                    text: new ol.style.Text({
                                        font: '20px Calibri',
                                        text: feature.get('index_num'),
                                        placement: 'point',
                                        fill: new ol.style.Fill({
                                            color: '#000'
                                        }),
                                        stroke: new ol.style.Stroke({
                                            color: '#fff',
                                            width: 3
                                        })
                                    }),
                                    fill: new ol.style.Fill({
                                        color: 'rgba(30,144,255,0.3)',
                                    })
                                })
                            ];
                        }

                        var frameLayer = new ol.layer.Vector({
                            source: frameSource,
                            style: styleFunction
                        });
                        map1.addLayer(frameLayer);
                        // map1.getView().fit(frameSource.getExtent());
                        // var features = framesGeoJson.getFeaturesCollection();
                        // console.log(features)
                        // features.forEach((feature) => {
                        //     var attribute = feature.get("attribute name");
                        //     console.log(attribute);
                        // });
                        $('.downloadBtn').on('click', (e) => {
                            let fileName = "export.geojson";
                            const data = framesGeoJson;
                            let blob = new Blob([JSON.stringify(data)], {
                                type: "'application/json'",
                            });
                            var href = URL.createObjectURL(blob);
                            // 從 Blob 取出資料
                            var link = document.createElement("a");
                            document.body.appendChild(link);
                            link.href = href;
                            link.download = fileName;
                            link.click();
                        })
                    });
                }

            })

        });
    }
    get_data();
})

