# bash script

NAMESPACE=tw-sgis
APP=tw-sgis-mapframeidentify
URL=mapframeidentify.sgis.tw
IMG=dkr.tw/sgis/mapframeidentify
IMGPORT=20010

# mkdir -p /nfs/domains/${APP}/files

cat << EOF | kubectl apply -n ${NAMESPACE} -f -
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ${APP}-ingress
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: "0"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "600"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "600"
  labels:
    app: ${APP}
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - ${URL}
    secretName: ${NAMESPACE}-secret
  rules:
  - host: ${URL}
    http:
      paths:
      - path: "/"
        pathType: Prefix
        backend:
          service:
            name: ${APP}-service
            port:
              number: ${IMGPORT}
---
apiVersion: v1
kind: Service
metadata:
  name: ${APP}-service
  labels:
    app: ${APP}
spec:
  ports:
  - name: web
    protocol: TCP
    port: ${IMGPORT}
    targetPort: ${IMGPORT}

  selector:
    app: ${APP}
  type: LoadBalancer
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${APP}
  labels:
    app: ${APP}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ${APP}
  template:
    metadata:
      labels:
        app: ${APP}
    spec:
      imagePullSecrets:
      - name: registrykey-dkr-tw
      containers:
      - name: ${APP}
        imagePullPolicy: Always
        image: ${IMG}
        ports:
        - containerPort: ${IMGPORT}
        volumeMounts:
        - name: localtime
          mountPath: /etc/localtime
        # - name: files
        #   mountPath: /files
      volumes:
      - name: localtime
        hostPath:
          #realpath /etc/localtime
          path: /usr/share/zoneinfo/Asia/Taipei
      # - name: files
      #   hostPath:
      #     path: /nfs/domains/${APP}/files
EOF


# 強制輪流更新
kubectl -n ${NAMESPACE} patch Deployment ${APP} -p "{\"spec\":{\"template\":{\"metadata\":{\"labels\":{\"date\":\"`date +'%s'`\"}}}}}"
