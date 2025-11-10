from pandas import DataFrame
import numpy as np
import pandas as pd
from sklearn import metrics, svm
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsRegressor

class Runtime:
    def __init__(self):
        data = DataFrame(columns=["cpu", "memory", "disk", 't', 'run_time'])
        for i in range(6):
            for j in range(7):
                try:
                    tmp = pd.read_csv("/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/kubeflow/data2/data{}_{}.csv".format(i, j), dtype=int)
                    data = pd.concat([data, tmp], ignore_index=True)
                except:
                    pass
        from sklearn.model_selection import train_test_split
        i = 0
        while i < data.shape[0]:
            if data.iloc[i]["run_time"] > 180:
                data.drop(data.index[i], inplace=True)
                i -= 1
            i += 1
        X = data[["cpu", "memory", 't']].to_numpy(dtype=np.float32)
        for i in range(len(X)):
            X[i] = [(X[i][0] - 1) / 100, (X[i][1] - 1) / 8, (X[i][2] - 1) / 1e5]
        Y = data['run_time'].to_numpy()
        for i in range(len(Y)):
            Y[i] = Y[i] / 600
        X_train, y_train = X, Y
        # self.model1 = LinearRegression()
        # self.model1.fit(X_train, y_train)
        # pred1 = self.model1.predict(X_train)
        # loss1 = metrics.root_mean_squared_error(y_train, pred1) * 600
        # print(loss1)
        # self.model2 = svm.SVR()
        # self.model2.fit(X_train, y_train)
        # pred1 = self.model2.predict(X_train)
        # loss1 = metrics.root_mean_squared_error(y_train, pred1) * 600
        # print(loss1)
        self.model3 = KNeighborsRegressor()
        self.model3.fit(X_train, y_train)
        # pred1 = self.model3.predict(X_train)
        # loss1 = metrics.root_mean_squared_error(y_train, pred1) * 600
        # print("model3", loss1)

    def predict(self, X):
        for i in range(len(X)):
            X[i] = [(X[i][0] - 1) / 100, (X[i][1] - 1) / 8, (X[i][2] - 1) / 1e5]

        # pred1 = self.model1.predict(X)
        # pred2 = self.model2.predict(X)
        pred3 = self.model3.predict(X)

        pred = []
        for i in range(len(pred3)):
            pred.append(pred3[i] * 600)
        return pred

if __name__ == "__main__":
    run = Runtime()
    data = DataFrame(columns=["cpu", "memory", "disk", 't', 'run_time'])
    for i in range(6):
        for j in range(7):
            try:
                tmp = pd.read_csv("/mnt/Data/user9/schedule_dir/simulation_platform/fog_compute/DRS/kubeflow/data2/data{}_{}.csv".format(i, j), dtype=int)
                data = pd.concat([data, tmp], ignore_index=True)
            except:
                pass
    from sklearn.model_selection import train_test_split

    i = 0
    while i < data.shape[0]:
        if data.iloc[i]["cpu"] > 98 or data.iloc[i]["memory"] > 7 or data.iloc[i]["t"] > 46395:
            data.drop(data.index[i], inplace=True)
            i -= 1
        i += 1
    X = data[["cpu", "memory", 't']].to_numpy(dtype=np.float32)
    print(max(X[:, 0]), max(X[:, 1]), max(X[:, 2]))
    Y = data['run_time'].to_numpy()
    pred = run.predict(X)
    print(metrics.root_mean_squared_error(Y, pred))