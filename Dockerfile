FROM busybox

ENV KUBECONFIG="/root/.kube/config"

WORKDIR /

COPY main /usr/local/bin/main
COPY config /root/.kube/config
COPY scheduler.conf /etc/kubernetes/scheduler.conf
COPY schedule-config.yaml /root/schedule-config.yaml
RUN #--network=host

CMD ["main"]