docker build -t mapframeidentify image

docker run \
  -it --rm \
  -v $PWD/image/src:/src \
  -p 20000:20010 \
  mapframeidentify
