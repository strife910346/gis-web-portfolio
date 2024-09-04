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
            new ol.layer.Tile({ source: xsource1 }),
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
                let lnglat = $("#dialog").data('lnglat');
                picPointLocation.push(picXY);
                console.log(picPointLocation);
                let lng = $('#lng').val();
                let lat = $('#lat').val();
                lnglat.push([lng, lat])
                console.log(lnglat);
                $('#lng').val('');
                $('#lat').val('');
                $("#dialog").dialog("close");
            },
            "取消": () => {
                $('#lng').val('');
                $('#lat').val('');
                $("#dialog").dialog("close");
            }
        }
    });
    // 資料傳後端
    const get_data = () => {
        let mapUrl, imgUrl;
        $('#index_map').on('change', async (e) => {
            readUrl(e.target);
            // 新增 formData，用formData把圖片塞進後端
            // let data = { 'image': e.target.files[0] }
            let data = new FormData();
            var map2;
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
                        mapUrl = '/uploads/' + e.target.files[0].name;
                        console.log(response.data)
                        // 輸出辨識結果
                        imgUrl = '/output/' + response.data.img_name;
                        if ($('#resultImg')) {
                            $('#resultImg').remove();
                            $('#transResult').append($('<img id="resultImg" style="z-index:1;"/>').attr('src', imgUrl));
                        } else {
                            $('#transResult').append($('<img id="resultImg" style="z-index:1;"/>').attr('src', imgUrl));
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
            // 把圖片投到座標空間上
            map2 = new ol.Map({
                layers: [
                    xlayer,
                    mlayer0,
                ],
                target: 'map2',
                view: new ol.View({
                    projection: projection,
                    center: ol.extent.getCenter(extent),
                    zoom: 0,
                    maxZoom: 8,
                }),
                logo: false,
                interactions: ol.interaction.defaults.defaults({
                    doubleClickZoom: false,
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
            $('#resultImg').on('click', (e) => {
                let size = 5;
                // console.log($('#resultImg').width(), $('#resultImg').height());
                let naturalW = $('#resultImg')[0].naturalWidth;
                let naturalH = $('#resultImg')[0].naturalHeight;
                let picW = $('#resultImg').width();
                let picH = $('#resultImg').height();
                let picX = Math.round(e.pageX - $('#resultImg').offset().left) * (naturalW / picW);
                let picY = (e.pageY - $('#resultImg').offset().top) * (naturalH / picH);
                let picXY = [Math.round(picX, 0), Math.round(picY, 0)]
                // $(this).parent().append(`<div style="z-index:50; width: ${size}px; height: ${size}px; background: black; position: absolute; top: ${picH + size}px; left: ${picW + size}px; border-radius: ${size}px"/>`);
                // 彈出視窗輸入經緯度
                $("#dialog").data('picXY', picXY);
                $("#dialog").data('picPointLocation', picPointLocation);
                $("#dialog").data('lnglat', lnglat);
                $("#dialog").dialog("open");
            })
        });
    }
    get_data();
})

