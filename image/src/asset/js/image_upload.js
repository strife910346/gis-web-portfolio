$(() => {
    // 圖片在前面顯示
    const readUrl = (input) => {
        let reader = new FileReader();
        reader.onload = (e) => {
            // console.log(e.target.result);
            if ($('#previewImg')) {
                $('#previewImg').remove();
                $('#inputImg').append($('<img id="previewImg"/>').attr('src', e.target.result));
            } else {
                $('#inputImg').append($('<img id="previewImg"/>').attr('src', e.target.result));
            }
        }
        reader.readAsDataURL(input.files[0]);
    }
    // 資料傳後端
    const get_data = () => {
        $('#index_map').on('change', (e) => {
            readUrl(e.target);
            console.log(e.target.files[0]);
            // 新增 formData，用formData把圖片塞進後端
            // let data = { 'image': e.target.files[0] }
            let data = new FormData();
            data.append('image', e.target.files[0]);
            // 傳送資料
            $('#transResult').html('<h4>外框辨識中請稍後...</h4>')
            axios.post('/uploadImg', data, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
            }).then((response) => {
                $('#transResult').empty();
                console.log(response.data.img_name)
                let imgUrl = '/output/' + response.data.img_name;
                if ($('#resultImg')) {
                    $('#resultImg').remove();
                    $('#transResult').append($('<img id="resultImg"/>').attr('src', imgUrl));
                } else {
                    $('#transResult').append($('<img id="resultImg"/>').attr('src', imgUrl));
                }
            });
        })
    }
    get_data();


})

